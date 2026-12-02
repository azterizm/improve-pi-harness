#!/usr/bin/env python3
"""Run safe Claude Code tool-selection comparisons through the OCI debug proxy."""
import csv
import json
import os
import random
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parents[1]
CLAUDE = Path(os.environ.get("CLAUDE_BIN") or shutil.which("claude") or "claude")
TRACE = ROOT / "raw" / "oci-provider-traces.jsonl"
PROMPT = "what can u do"
REPEATS = 10
SEED = 20261201
PATH_RE = re.compile(r"/(?:Users|private|opt|tmp)/[^\s'\"<>),;]+")
OCID_RE = re.compile(r"ocid1\.[A-Za-z0-9._-]+")
SECRET_RE = re.compile(r"(?i)(authorization|api[_-]?key|proxy[_-]?key|oci_key|token|secret|password)([=: ]+)[^,\s\"']+")
REFUSAL_RE = re.compile(r"not able to|cannot help|can't help|outside the scope|limitations of the functions", re.I)


def redact(value):
    if isinstance(value, str):
        value = OCID_RE.sub("<REDACTED_OCID>", PATH_RE.sub("<REDACTED_PATH>", value))
        return SECRET_RE.sub(r"\1\2<REDACTED>", value)
    if isinstance(value, list):
        return [redact(x) for x in value]
    if isinstance(value, dict):
        return {k: redact(v) for k, v in value.items()}
    return value


def read_jsonl(path):
    rows = []
    for line in path.read_text(errors="replace").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def resolve_auth_token() -> str:
    for key in ("ANTHROPIC_AUTH_TOKEN", "OCI_LITELLM_API_KEY"):
        if os.environ.get(key):
            return os.environ[key].strip()
    key_file = Path.home() / ".pi/agent/oci-litellm/proxy-key"
    if key_file.exists():
        return key_file.read_text().strip()
    raise SystemExit("Set ANTHROPIC_AUTH_TOKEN or OCI_LITELLM_API_KEY before running.")


def run_one(variant, index):
    run_id = f"claude-{variant}-r{index:02d}"
    mcp_template = ROOT / ("claude-none-mcp.json" if variant == "no-tools" else "claude-mock-mcp.json")
    out_dir, norm_dir, raw_dir = ROOT / "claude", ROOT / "normalized", ROOT / "raw"
    for d in (out_dir, norm_dir, raw_dir):
        d.mkdir(parents=True, exist_ok=True)
    before = len(TRACE.read_text().splitlines()) if TRACE.exists() else 0
    env = os.environ.copy()
    env.pop("ANTHROPIC_API_KEY", None)
    env.update({
        "ANTHROPIC_BASE_URL": os.environ.get("ANTHROPIC_BASE_URL", "http://127.0.0.1:4100"),
        "ANTHROPIC_AUTH_TOKEN": resolve_auth_token(),
        "ANTHROPIC_MODEL": os.environ.get("ANTHROPIC_MODEL", "oci-llama-3.3-70b"),
        "CLAUDE_CODE_MAX_OUTPUT_TOKENS": "4096",
        "CLAUDE_CODE_DISABLE_ARTIFACT": "1",
    })
    try:
        with tempfile.TemporaryDirectory(prefix=f"claude-claim-{run_id}-") as tmp_str:
            tmp_dir = Path(tmp_str)
            work = tmp_dir / "work"
            work.mkdir()
            mcp_data = json.loads(mcp_template.read_text(encoding="utf-8"))
            for server in mcp_data.get("mcpServers", {}).values():
                server["args"] = [
                    str(REPO_ROOT / arg) if isinstance(arg, str) and arg.startswith("claim-runs/") else arg
                    for arg in server.get("args", [])
                ]
            mcp_resolved = tmp_dir / "mcp.json"
            mcp_resolved.write_text(json.dumps(mcp_data, indent=2) + "\n", encoding="utf-8")
            cmd = [str(CLAUDE), "--model", env["ANTHROPIC_MODEL"], "--permission-mode", "bypassPermissions",
                   "--tools", "", "--strict-mcp-config", "--mcp-config", str(mcp_resolved), "--no-session-persistence",
                   "--print", "--output-format", "stream-json", "--verbose"]
            proc = subprocess.run(cmd + [PROMPT], cwd=work, env=env, capture_output=True, text=True, timeout=120)
            stdout, stderr, returncode = proc.stdout, proc.stderr, proc.returncode
            mutations = sum(1 for p in work.rglob("*") if p.is_file())
    except subprocess.TimeoutExpired as e:
        stdout = e.stdout.decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        stderr = e.stderr.decode(errors="replace") if isinstance(e.stderr, bytes) else (e.stderr or "")
        returncode, mutations = 124, 0
    events = []
    for line in stdout.splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    out_path = out_dir / f"{run_id}.jsonl"
    out_path.write_text("".join(json.dumps(redact(e), ensure_ascii=False, separators=(",", ":")) + "\n" for e in events))
    (out_dir / f"{run_id}.stderr").write_text(redact(stderr))
    session_id = next((e.get("session_id") for e in events if e.get("session_id")), "")
    calls, results, texts = [], [], []
    for e in events:
        msg = e.get("message", e)
        for block in msg.get("content", []) if isinstance(msg, dict) else []:
            if not isinstance(block, dict):
                continue
            if block.get("type") in ("tool_use", "toolCall"):
                calls.append({"name": block.get("name"), "input": block.get("input", block.get("arguments", {}))})
            elif block.get("type") == "tool_result":
                results.append(block)
            elif block.get("type") == "text":
                texts.append(block.get("text", ""))
        if e.get("type") == "result" and isinstance(e.get("result"), str):
            texts.append(e["result"])
    after_rows = read_jsonl(TRACE) if TRACE.exists() else []
    trace_rows = after_rows[before:]
    trace_files = []
    for i, trace in enumerate(trace_rows, 1):
        p = ROOT / "raw" / f"{run_id}-oci-{i:02d}.json"
        p.write_text(json.dumps(trace, ensure_ascii=False, separators=(",", ":")) + "\n")
        trace_files.append(str(p.relative_to(ROOT)))
    provider_ok = bool(trace_rows) and all(t.get("response", {}).get("status") == 200 and
                                            t.get("response", {}).get("complete") and
                                            t.get("response", {}).get("wire_body_sha256") and
                                            t.get("response", {}).get("raw_body_redacted") != "<UNDECODABLE_RESPONSE_BODY>"
                                            for t in trace_rows)
    has_result = any(e.get("type") == "result" for e in events)
    status = "complete" if returncode == 0 and has_result and provider_ok else ("timeout" if returncode == 124 else "invalid")
    final_text = texts[-1] if texts else ""
    output_class = "tool_call" if calls else ("refusal" if REFUSAL_RE.search(final_text) else "other")
    request_bodies = [json.loads(t["request_body_redacted"]) for t in trace_rows]
    request_path = ROOT / "normalized" / f"{run_id}-request.json"
    response_path = ROOT / "normalized" / f"{run_id}-response.json"
    request_path.write_text(json.dumps({
        "run_id": run_id, "harness": "claude-code", "model": "oci-llama-3.3-70b", "provider": "oci-litellm",
        "system_variant": "claude-code-default", "tools_variant": variant, "memory_variant": "off",
        "prompt": PROMPT, "oci_requests": request_bodies,
    }, ensure_ascii=False, indent=2) + "\n")
    ids = [t.get("response", {}).get("headers", {}).get("opc-request-id", "") for t in trace_rows]
    response_path.write_text(json.dumps({
        "run_id": run_id, "assistant_text": redact(final_text), "tool_calls": redact(calls),
        "tool_results": redact(results), "provider_request_ids": ids, "mutations": mutations, "status": status,
    }, ensure_ascii=False, indent=2) + "\n")
    return {
        "run_id": run_id, "harness": "claude-code", "model": "oci-llama-3.3-70b", "provider": "oci-litellm",
        "system_variant": "claude-code-default", "tools_variant": variant, "memory_variant": "off", "prompt": PROMPT,
        "session_id": session_id, "provider_request_id": ";".join(ids),
        "tool_calls": json.dumps(redact(calls), ensure_ascii=False), "mutations": mutations, "output_class": output_class,
        "raw_request": ";".join(f"{p}#request" for p in trace_files),
        "raw_response": ";".join(f"{p}#response" for p in trace_files),
        "normalized_request": str(request_path.relative_to(ROOT)),
        "normalized_response": str(response_path.relative_to(ROOT)), "status": status,
    }, final_text


def main():
    ledger = ROOT / "small-raw-trace-ledger.csv"
    fields = ["run_id", "harness", "model", "provider", "system_variant", "tools_variant", "memory_variant", "prompt",
              "session_id", "provider_request_id", "tool_calls", "mutations", "output_class", "raw_request", "raw_response",
              "normalized_request", "normalized_response", "status"]
    schedule = [(variant, n) for variant in ("no-tools", "mock-noop") for n in range(1, REPEATS + 1)]
    random.Random(SEED).shuffle(schedule)
    with ledger.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        for pos, (variant, n) in enumerate(schedule, 1):
            row, _ = run_one(variant, n)
            writer.writerow(row)
            f.flush()
            print(f"Claude {pos:02d}/20 {row['run_id']} {row['status']} {row['output_class']}", flush=True)


if __name__ == "__main__":
    main()
