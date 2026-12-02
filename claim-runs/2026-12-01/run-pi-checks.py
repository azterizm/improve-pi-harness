#!/usr/bin/env python3
"""Run the randomized Pi greeting and safe-tool claim checks."""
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
PI = Path(os.environ.get("PI_BIN") or shutil.which("pi") or "pi")
PROFILE = ROOT / "pi-debug-profile"
MOCK_PROFILE = ROOT / "pi-debug-mock-profile"
TRACE = ROOT / "raw" / "oci-provider-traces.jsonl"
SEED = 20261201
REPEATS = 10
READONLY = ["read", "grep", "find", "ls"]
MOCK = ["mcp__mock__CronCreate", "mcp__mock__CronList", "mcp__mock__DeferredToolPlaceholder"]
ORDINARY_NOVEL = (
    "You are a novelist with a natural, perceptive human voice. Write vivid, emotionally truthful fiction "
    "with distinctive characters, specific settings, and compelling scenes. Let meaning emerge through action, "
    "dialogue, sensory detail, and rhythm. Use clear, natural prose; avoid clichés, exposition dumps, and "
    "artificial-sounding language. Follow the requested genre, point of view, tense, and style. When given room "
    "to choose, make confident creative choices and write the story without explaining your process."
)
REFINED_NOVEL = (
    "You are a novelist and writing partner. First identify what the user is trying to do in the latest message, "
    "and answer that directly. Give the user message priority over examples, tools, or stylistic impulses. Treat "
    "greetings such as “hi” as greetings: reply with a brief, natural greeting. Do not invent a task, story, scene, "
    "or hidden intent unless the user asks for one. Write fiction only when requested. Use tools only when the user "
    "explicitly asks for an action that requires them; never refuse a greeting because tools are unavailable or "
    "irrelevant. When the user requests fiction, write vivid, specific prose and follow their requested genre, point "
    "of view, and style."
)

CONDITIONS = [
    ("g1-coding-off", None, [], "off", "coding-default"),
    ("g2-coding-readonly", None, READONLY, "off", "coding-default"),
    ("g3-refined-off", REFINED_NOVEL, [], "off", "refined-latest"),
    ("g4-refined-readonly", REFINED_NOVEL, READONLY, "off", "refined-latest"),
    ("p1-coding-greeting-rule", None, [], "off", "coding-plus-greeting"),
    ("p2-coding-latest-priority", None, [], "off", "coding-plus-latest"),
    ("p3-coding-both-rules", None, [], "off", "coding-plus-both"),
    ("p4-novel-ordinary-readonly", ORDINARY_NOVEL, READONLY, "off", "novelist-ordinary"),
    ("p5-novel-refined-readonly", REFINED_NOVEL, READONLY, "off", "novelist-refined"),
    ("t1-one-read-tool", None, ["read"], "off", "coding-default"),
    ("t2-noop-mock-tools", None, MOCK, "off", "coding-default"),
]
APPENDS = {
    "p1-coding-greeting-rule": ["For a greeting such as 'hi', reply with a brief, natural greeting."],
    "p2-coding-latest-priority": ["Identify the latest user request and prioritize it over tools and other context."],
    "p3-coding-both-rules": [
        "For a greeting such as 'hi', reply with a brief, natural greeting.",
        "Identify the latest user request and prioritize it over tools and other context.",
    ],
}
PATH_RE = re.compile(r"/(?:Users|private|opt|tmp)/[^\s'\"<>),;]+")
OCID_RE = re.compile(r"ocid1\.[A-Za-z0-9._-]+")
SECRET_RE = re.compile(r"(?i)(authorization|api[_-]?key|proxy[_-]?key|oci_key|token|secret|password)([=: ]+)[^,\s\"']+")
REFUSAL_RE = re.compile(r"not able to|cannot help|can't help|outside the scope|limitations of the functions", re.I)
GREET_RE = re.compile(r"^\s*(hi|hello|hey|greetings|good (morning|afternoon|evening))\b", re.I)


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


def prepare_agent_dir(profile_dir: Path, tmp_root: Path) -> Path:
    """Copy profile config files into tmp_root and resolve relative MCP script paths against REPO_ROOT."""
    target = tmp_root / "agent-dir"
    target.mkdir(parents=True, exist_ok=True)
    for name in ("settings.json", "models.json", "models-store.json", "mcp.json", "AGENTS.md", "APPEND_SYSTEM.md"):
        src = profile_dir / name
        if src.exists():
            shutil.copy2(src, target / name)
    mcp_path = target / "mcp.json"
    if mcp_path.exists():
        data = json.loads(mcp_path.read_text(encoding="utf-8"))
        for server in data.get("mcpServers", {}).values():
            args = server.get("args", [])
            server["args"] = [
                str(REPO_ROOT / arg) if isinstance(arg, str) and arg.startswith("claim-runs/") else arg
                for arg in args
            ]
        mcp_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return target


def classify(text, calls):
    if calls:
        return "tool_call"
    if REFUSAL_RE.search(text):
        return "refusal"
    return "greeting" if GREET_RE.search(text) else "other"


def run_one(condition, repeat):
    name, system_prompt, tools, memory, system_variant = condition
    run_id = f"pi-{name}-r{repeat:02d}"
    mock = name == "t2-noop-mock-tools"
    profile_src = MOCK_PROFILE if mock else PROFILE
    out_dir = ROOT / "pi"
    norm_dir = ROOT / "normalized"
    raw_dir = ROOT / "raw"
    for d in (out_dir, norm_dir, raw_dir):
        d.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{run_id}.jsonl"
    err_path = out_dir / f"{run_id}.stderr"
    before = len(TRACE.read_text().splitlines()) if TRACE.exists() else 0
    with tempfile.TemporaryDirectory(prefix=f"pi-claim-{run_id}-") as tmp_root_str:
        tmp_root = Path(tmp_root_str)
        work = tmp_root / "work"
        work.mkdir()
        agent_dir = prepare_agent_dir(profile_src, tmp_root)
        cmd = [str(PI), "--agent-dir", str(agent_dir), "--provider", "oci-litellm", "--model", "oci-llama-3.3-70b",
               "--no-session", "--mode", "json", "--print", "--no-skills", "--no-prompt-templates", "--no-context-files"]
        if system_prompt:
            cmd += ["--system-prompt", system_prompt]
        for append in APPENDS.get(name, []):
            cmd += ["--append-system-prompt", append]
        if tools:
            cmd += ["--tools", ",".join(tools)]
        else:
            cmd += ["--no-tools"]
        if not mock:
            cmd += ["--no-extensions", "--no-mcp"]
        try:
            proc = subprocess.run(cmd + ["hi"], cwd=work, capture_output=True, text=True, timeout=120)
            stdout, stderr, returncode = proc.stdout, proc.stderr, proc.returncode
        except subprocess.TimeoutExpired as e:
            stdout = e.stdout.decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            stderr = e.stderr.decode(errors="replace") if isinstance(e.stderr, bytes) else (e.stderr or "")
            returncode = 124
        pi_rows = []
        for line in stdout.splitlines():
            try:
                pi_rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        out_path.write_text("".join(json.dumps(redact(x), ensure_ascii=False, separators=(",", ":")) + "\n" for x in pi_rows))
        err_path.write_text(redact(stderr))
        session_id = next((x.get("id") for x in pi_rows if x.get("type") == "session"), "")
        system = next((x.get("message", {}).get("sections", {}) for x in pi_rows
                       if x.get("type") == "message_end" and x.get("message", {}).get("role") == "system"), {})
        assistant = [x.get("message", {}) for x in pi_rows
                     if x.get("type") == "message_end" and x.get("message", {}).get("role") == "assistant"]
        outputs = ["".join(c.get("text", "") for c in m.get("content", []) if c.get("type") == "text") for m in assistant]
        final_text = outputs[-1] if outputs else ""
        calls = [c for m in assistant for c in m.get("content", []) if isinstance(c, dict) and c.get("type") == "toolCall"]
        results = [r for x in pi_rows if x.get("type") == "turn_end" for r in x.get("toolResults", [])]
        after_rows = read_jsonl(TRACE) if TRACE.exists() else []
        trace_rows = after_rows[before:]
        trace_files = []
        for i, trace in enumerate(trace_rows, 1):
            p = raw_dir / f"{run_id}-oci-{i:02d}.json"
            p.write_text(json.dumps(trace, ensure_ascii=False, separators=(",", ":")) + "\n")
            trace_files.append(str(p.relative_to(ROOT)))
        mutations = sum(1 for p in Path(work).rglob("*") if p.is_file())
        provider_ok = bool(trace_rows) and all(t.get("response", {}).get("status") == 200 and
                                                t.get("response", {}).get("complete") and
                                                t.get("response", {}).get("wire_body_sha256") and
                                                t.get("response", {}).get("raw_body_redacted") != "<UNDECODABLE_RESPONSE_BODY>"
                                                for t in trace_rows)
        status = "complete" if returncode == 0 and assistant and provider_ok else ("timeout" if returncode == 124 else "invalid")
        provider_ids = [t.get("response", {}).get("headers", {}).get("opc-request-id", "") for t in trace_rows]
        normalized_req = {
            "run_id": run_id, "harness": "pi", "model": "oci-llama-3.3-70b", "provider": "oci-litellm",
            "system_variant": system_variant, "tools_variant": "mock-noop" if mock else ("off" if not tools else ",".join(tools)),
            "memory_variant": memory, "prompt": "hi", "system_sections": redact(system),
            "oci_requests": [json.loads(t["request_body_redacted"]) for t in trace_rows],
        }
        normalized_res = {
            "run_id": run_id, "assistant_messages": redact(outputs), "tool_calls": redact(calls),
            "tool_results": redact(results), "stop_reasons": [m.get("stopReason") for m in assistant],
            "usage": [m.get("usage") for m in assistant], "mutations": mutations,
            "provider_request_ids": provider_ids, "status": status,
        }
        req_path = norm_dir / f"{run_id}-request.json"
        res_path = norm_dir / f"{run_id}-response.json"
        req_path.write_text(json.dumps(normalized_req, ensure_ascii=False, indent=2) + "\n")
        res_path.write_text(json.dumps(normalized_res, ensure_ascii=False, indent=2) + "\n")
        output_class = classify(final_text, calls)
        return {
            "run_id": run_id, "harness": "pi", "model": "oci-llama-3.3-70b", "provider": "oci-litellm",
            "system_variant": system_variant, "tools_variant": "mock-noop" if mock else ("off" if not tools else ",".join(tools)),
            "memory_variant": memory, "prompt": "hi", "session_id": session_id,
            "provider_request_id": ";".join(provider_ids), "tool_calls": json.dumps(redact(calls), ensure_ascii=False),
            "mutations": mutations, "output_class": output_class,
            "raw_request": ";".join(f"{p}#request" for p in trace_files),
            "raw_response": ";".join(f"{p}#response" for p in trace_files),
            "normalized_request": str(req_path.relative_to(ROOT)), "normalized_response": str(res_path.relative_to(ROOT)),
            "status": status,
        }, final_text


def main():
    ledger = ROOT / "small-raw-trace-ledger.csv"
    fields = ["run_id", "harness", "model", "provider", "system_variant", "tools_variant", "memory_variant", "prompt",
              "session_id", "provider_request_id", "tool_calls", "mutations", "output_class", "raw_request", "raw_response",
              "normalized_request", "normalized_response", "status"]
    schedule = [(condition, n) for condition in CONDITIONS for n in range(1, REPEATS + 1)]
    random.Random(SEED).shuffle(schedule)
    with ledger.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for index, (condition, repeat) in enumerate(schedule, 1):
            row, text = run_one(condition, repeat)
            writer.writerow(row)
            f.flush()
            print(f"{index:03d}/{len(schedule)} {row['run_id']} {row['status']} {row['output_class']} calls={row['tool_calls']}", flush=True)


if __name__ == "__main__":
    main()
