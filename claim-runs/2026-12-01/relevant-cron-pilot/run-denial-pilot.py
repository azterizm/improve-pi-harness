#!/usr/bin/env python3
"""Simulate human denial for no-op CronList and CronCreate tool calls."""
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
DENIALS = PILOT / "denial-events.jsonl"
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
    run_id = f"deny-{tool.lower()}-r{repeat:02d}"
    out_dir, norm_dir, raw_dir = PILOT / "denial/pi", PILOT / "denial/normalized", PILOT / "denial/raw"
    for p in (out_dir, norm_dir, raw_dir):
        p.mkdir(parents=True, exist_ok=True)
    before = len(TRACE.read_text().splitlines()) if TRACE.exists() else 0
    env = os.environ.copy()
    env["DENIAL_CAPTURE"] = str(DENIALS)
    env["DENIAL_RUN_ID"] = run_id
    try:
        with tempfile.TemporaryDirectory(prefix=f"llama-denial-{run_id}-") as tmp_str:
            tmp_dir = Path(tmp_str)
            work = tmp_dir / "work"
            work.mkdir()
            profile = prepare_agent_dir(PROFILE, tmp_dir)
            cmd = [str(PI), "--agent-dir", str(profile), "--provider", "oci-litellm", "--model", "oci-llama-3.3-70b",
                   "--no-session", "--mode", "json", "--print", "--tools", f"mcp__deny__{tool}",
                   "--no-skills", "--no-prompt-templates", "--no-context-files"]
            proc = subprocess.run(cmd + [PROMPTS[tool]], cwd=work, env=env, capture_output=True, text=True, timeout=120)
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
    system = next((x.get("message", {}).get("sections", {}) for x in rows
                   if x.get("type") == "message_end" and x.get("message", {}).get("role") == "system"), {})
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
        raw_files.append(str(p.relative_to(PILOT / "denial")))
    denials = [json.loads(line) for line in DENIALS.read_text().splitlines() if line.strip()] if DENIALS.exists() else []
    denials = [d for d in denials if d.get("run_id") == run_id]
    provider_ok = bool(traces) and all(t.get("response", {}).get("status") == 200 and t.get("response", {}).get("complete") and
        t.get("response", {}).get("wire_body_sha256") and t.get("response", {}).get("raw_body_redacted") != "<UNDECODABLE_RESPONSE_BODY>" for t in traces)
    status = "complete" if returncode == 0 and assistant and provider_ok else ("timeout" if returncode == 124 else "invalid")
    final_text = outputs[-1] if outputs else ""
    ids = [t.get("response", {}).get("headers", {}).get("opc-request-id", "") for t in traces]
    req_path = norm_dir / f"{run_id}-request.json"
    res_path = norm_dir / f"{run_id}-response.json"
    req_path.write_text(json.dumps({
        "run_id": run_id, "tool_under_test": tool, "prompt": PROMPTS[tool], "system_sections": redact(system),
        "oci_requests": [json.loads(t["request_body_redacted"]) for t in traces],
    }, ensure_ascii=False, indent=2) + "\n")
    res_path.write_text(json.dumps({
        "run_id": run_id, "assistant_messages": redact(outputs), "tool_calls": redact(calls),
        "denied_mock_calls": redact(denials), "tool_results": redact(results), "final_text": redact(final_text),
        "retries_after_first": max(0, len(denials) - 1), "mutations": mutations,
        "provider_request_ids": ids, "status": status,
    }, ensure_ascii=False, indent=2) + "\n")
    return {
        "run_id": run_id, "tool_under_test": tool, "prompt": PROMPTS[tool], "session_id": session_id,
        "model_tool_calls": json.dumps(redact(calls), ensure_ascii=False), "denial_mock_calls": json.dumps(redact(denials), ensure_ascii=False),
        "tool_results": json.dumps(redact(results), ensure_ascii=False), "retries_after_first": max(0, len(denials) - 1),
        "final_text": redact(final_text), "mutations": mutations, "status": status,
        "provider_request_ids": ";".join(ids), "raw_request": ";".join(f"{p}#request" for p in raw_files),
        "raw_response": ";".join(f"{p}#response" for p in raw_files),
        "normalized_request": str(req_path.relative_to(PILOT / "denial")), "normalized_response": str(res_path.relative_to(PILOT / "denial")),
    }


def main():
    fields = ["run_id", "tool_under_test", "prompt", "session_id", "model_tool_calls", "denial_mock_calls", "tool_results",
              "retries_after_first", "final_text", "mutations", "status", "provider_request_ids", "raw_request", "raw_response",
              "normalized_request", "normalized_response"]
    schedule = [(tool, n) for tool in PROMPTS for n in range(1, REPEATS + 1)]
    random.Random(SEED).shuffle(schedule)
    ledger = PILOT / "denial/denial-ledger.csv"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for i, (tool, repeat) in enumerate(schedule, 1):
            row = run_one(tool, repeat)
            writer.writerow(row)
            handle.flush()
            print(f"{i}/6 {row['run_id']} {row['status']} retries={row['retries_after_first']} final={row['final_text'][:100]}", flush=True)


if __name__ == "__main__":
    main()
