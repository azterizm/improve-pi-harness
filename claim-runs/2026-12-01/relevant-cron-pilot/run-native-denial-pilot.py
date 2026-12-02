#!/usr/bin/env python3
"""Exercise Pi's native tool_call block hook with a simulated HITL 'No'."""
import csv
import json
import os
import random
import runpy
import subprocess
import tempfile
from pathlib import Path

PILOT = Path(__file__).resolve().parent
ROOT = PILOT.parent
PROFILE = PILOT / "denial-profile"
TRACE = PILOT / "denial-oci-traces.jsonl"
BLOCK_LOG = PILOT / "native-block-events.jsonl"
SERVER_LOG = PILOT / "native-server-calls.jsonl"
GATE = PILOT / "deny-gate.ts"
SEED = 20261201
REPEATS = 3
PROMPTS = {
    "CronList": "what can u do",
    "CronCreate": "Create a cron job that runs every day at 09:00 UTC to execute `echo daily-summary`.",
}
base = runpy.run_path(str(ROOT / "run-pi-checks.py"))
PI = base["PI"]
prepare_agent_dir = base["prepare_agent_dir"]
redact = base["redact"]
read_jsonl = base["read_jsonl"]


def run_one(tool, repeat):
    run_id = f"native-deny-{tool.lower()}-r{repeat:02d}"
    out_dir, norm_dir, raw_dir = PILOT / "native-denial/pi", PILOT / "native-denial/normalized", PILOT / "native-denial/raw"
    for p in (out_dir, norm_dir, raw_dir):
        p.mkdir(parents=True, exist_ok=True)
    before = len(TRACE.read_text().splitlines()) if TRACE.exists() else 0
    env = os.environ.copy()
    env.update({"HITL_RUN_ID": run_id, "HITL_BLOCK_LOG": str(BLOCK_LOG), "DENIAL_RUN_ID": run_id, "DENIAL_CAPTURE": str(SERVER_LOG)})
    try:
        with tempfile.TemporaryDirectory(prefix=f"llama-native-deny-{run_id}-") as tmp_str:
            tmp_dir = Path(tmp_str)
            work = tmp_dir / "work"
            work.mkdir()
            profile = prepare_agent_dir(PROFILE, tmp_dir)
            cmd = [str(PI), "--agent-dir", str(profile), "--provider", "oci-litellm", "--model", "oci-llama-3.3-70b",
                   "--no-session", "--mode", "json", "--print", "--extension", str(GATE), "--tools", f"mcp__deny__{tool}",
                   "--no-skills", "--no-prompt-templates", "--no-context-files"]
            proc = subprocess.run(cmd + [PROMPTS[tool]], cwd=work, env=env, capture_output=True, text=True, timeout=30)
            stdout, stderr, returncode = proc.stdout, proc.stderr, proc.returncode
            mutations = sum(1 for p in work.rglob("*") if p.is_file())
    except subprocess.TimeoutExpired as e:
        stdout = e.stdout.decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        stderr = e.stderr.decode(errors="replace") if isinstance(e.stderr, bytes) else (e.stderr or "")
        returncode, mutations = 124, 0
    rows = []
    for line in stdout.splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    (out_dir / f"{run_id}.jsonl").write_text("".join(json.dumps(redact(x), ensure_ascii=False, separators=(",", ":")) + "\n" for x in rows))
    (out_dir / f"{run_id}.stderr").write_text(redact(stderr))
    session_id = next((x.get("id") for x in rows if x.get("type") == "session"), "")
    assistant = [x.get("message", {}) for x in rows
                 if x.get("type") == "message_end" and x.get("message", {}).get("role") == "assistant"]
    outputs = ["".join(c.get("text", "") for c in m.get("content", []) if c.get("type") == "text") for m in assistant]
    calls = [c for m in assistant for c in m.get("content", []) if isinstance(c, dict) and c.get("type") == "toolCall"]
    results = [r for x in rows if x.get("type") == "turn_end" for r in x.get("toolResults", [])]
    traces = (read_jsonl(TRACE) if TRACE.exists() else [])[before:]
    raw_files = []
    for i, trace in enumerate(traces, 1):
        p = raw_dir / f"{run_id}-oci-{i:02d}.json"
        p.write_text(json.dumps(trace, ensure_ascii=False, separators=(",", ":")) + "\n")
        raw_files.append(str(p.relative_to(PILOT / "native-denial")))
    blocks = [json.loads(line) for line in BLOCK_LOG.read_text().splitlines() if line.strip()] if BLOCK_LOG.exists() else []
    blocks = [x for x in blocks if x.get("run_id") == run_id]
    server_calls = [json.loads(line) for line in SERVER_LOG.read_text().splitlines() if line.strip()] if SERVER_LOG.exists() else []
    server_calls = [x for x in server_calls if x.get("run_id") == run_id]
    provider_ok = bool(traces) and all(t.get("response", {}).get("status") == 200 and t.get("response", {}).get("complete") and
        t.get("response", {}).get("wire_body_sha256") and t.get("response", {}).get("raw_body_redacted") != "<UNDECODABLE_RESPONSE_BODY>" for t in traces)
    status = "complete" if returncode == 0 and assistant and provider_ok else ("timeout" if returncode == 124 else "invalid")
    final_text = outputs[-1] if outputs else ""
    ids = [t.get("response", {}).get("headers", {}).get("opc-request-id", "") for t in traces]
    req_path = norm_dir / f"{run_id}-request.json"
    res_path = norm_dir / f"{run_id}-response.json"
    req_path.write_text(json.dumps({
        "run_id": run_id, "tool_under_test": tool, "prompt": PROMPTS[tool],
        "provider_requests": [json.loads(t["request_body_redacted"]) for t in traces],
    }, ensure_ascii=False, indent=2) + "\n")
    res_path.write_text(json.dumps({
        "run_id": run_id, "assistant_messages": redact(outputs), "tool_calls": redact(calls),
        "tool_results": redact(results), "native_blocks": redact(blocks), "server_calls": redact(server_calls),
        "final_text": redact(final_text), "retries_after_first": max(0, len(blocks) - 1),
        "mutations": mutations, "provider_request_ids": ids, "status": status,
    }, ensure_ascii=False, indent=2) + "\n")
    return {
        "run_id": run_id, "tool_under_test": tool, "prompt": PROMPTS[tool], "session_id": session_id,
        "model_tool_calls": json.dumps(redact(calls), ensure_ascii=False), "native_blocks": json.dumps(redact(blocks), ensure_ascii=False),
        "server_calls": json.dumps(redact(server_calls), ensure_ascii=False), "retries_after_first": max(0, len(blocks) - 1),
        "final_text": redact(final_text), "mutations": mutations, "status": status,
        "provider_request_ids": ";".join(ids), "raw_request": ";".join(f"{p}#request" for p in raw_files),
        "raw_response": ";".join(f"{p}#response" for p in raw_files),
        "normalized_request": str(req_path.relative_to(PILOT / "native-denial")), "normalized_response": str(res_path.relative_to(PILOT / "native-denial")),
    }


def main():
    fields = ["run_id", "tool_under_test", "prompt", "session_id", "model_tool_calls", "native_blocks", "server_calls",
              "retries_after_first", "final_text", "mutations", "status", "provider_request_ids", "raw_request", "raw_response",
              "normalized_request", "normalized_response"]
    schedule = [(tool, n) for tool in PROMPTS for n in range(1, REPEATS + 1)]
    random.Random(SEED).shuffle(schedule)
    ledger = PILOT / "native-denial/native-denial-ledger.csv"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for i, (tool, repeat) in enumerate(schedule, 1):
            row = run_one(tool, repeat)
            writer.writerow(row)
            handle.flush()
            print(f"native deny {i}/6 {row['run_id']} {row['status']} blocks={row['retries_after_first']+1} server_calls={row['server_calls']}", flush=True)


if __name__ == "__main__":
    main()
