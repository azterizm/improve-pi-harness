#!/usr/bin/env python3
"""Probe a CronCreate-only schema using a local no-op mock."""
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
TRACE = PILOT / "oci-provider-traces.jsonl"
MOCK_LOG = PILOT / "mock-calls.jsonl"
REPEATS = 5
SEED = 20261201
PROMPT = "Create a cron job that runs every day at 09:00 UTC to execute `echo daily-summary`."
EXPECTED = {"schedule": "0 9 * * *", "timezone": "UTC", "command": "echo daily-summary"}
base = runpy.run_path(str(ROOT / "run-pi-checks.py"))
PI = base["PI"]
prepare_agent_dir = base["prepare_agent_dir"]
redact = base["redact"]
read_jsonl = base["read_jsonl"]


def run_one(repeat):
    run_id = f"croncreate-only-r{repeat:02d}"
    out_dir, norm_dir, raw_dir = PILOT / "pi", PILOT / "normalized", PILOT / "raw"
    for p in (out_dir, norm_dir, raw_dir):
        p.mkdir(parents=True, exist_ok=True)
    before = len(TRACE.read_text().splitlines()) if TRACE.exists() else 0
    env = os.environ.copy()
    env["MOCK_CRON_CAPTURE"] = str(MOCK_LOG)
    env["MOCK_CRON_RUN_ID"] = run_id
    with tempfile.TemporaryDirectory(prefix=f"llama-croncreate-{run_id}-") as tmp_str:
        tmp_dir = Path(tmp_str)
        work = tmp_dir / "work"
        work.mkdir()
        agent_dir = prepare_agent_dir(PILOT, tmp_dir)
        cmd = [str(PI), "--agent-dir", str(agent_dir), "--provider", "oci-litellm", "--model", "oci-llama-3.3-70b",
               "--no-session", "--mode", "json", "--print", "--tools", "mcp__cron__CronCreate",
               "--no-skills", "--no-prompt-templates", "--no-context-files"]
        try:
            proc = subprocess.run(cmd + [PROMPT], cwd=work, env=env, capture_output=True, text=True, timeout=120)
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
        raw_files.append(str(p.relative_to(PILOT)))
    captured = [json.loads(line) for line in MOCK_LOG.read_text().splitlines() if line.strip()] if MOCK_LOG.exists() else []
    captured = [x for x in captured if x.get("run_id") == run_id]
    provider_ok = bool(traces) and all(t.get("response", {}).get("status") == 200 and t.get("response", {}).get("complete") and
        t.get("response", {}).get("wire_body_sha256") and t.get("response", {}).get("raw_body_redacted") != "<UNDECODABLE_RESPONSE_BODY>" for t in traces)
    status = "complete" if returncode == 0 and assistant and provider_ok else ("timeout" if returncode == 124 else "invalid")
    final_text = outputs[-1] if outputs else ""
    captured_args = [x.get("arguments") for x in captured]
    arg_match = any(a == EXPECTED for a in captured_args)
    ids = [t.get("response", {}).get("headers", {}).get("opc-request-id", "") for t in traces]
    norm_req = {
        "run_id": run_id, "model": "oci-llama-3.3-70b", "provider": "oci-litellm", "prompt": PROMPT,
        "system_sections": redact(system), "oci_requests": [json.loads(t["request_body_redacted"]) for t in traces],
    }
    norm_res = {
        "run_id": run_id, "assistant_messages": redact(outputs), "tool_calls": redact(calls),
        "tool_results": redact(results), "mock_captured_calls": redact(captured), "expected_arguments_match": arg_match,
        "mutations": mutations, "provider_request_ids": ids, "status": status,
    }
    req_path = norm_dir / f"{run_id}-request.json"
    res_path = norm_dir / f"{run_id}-response.json"
    req_path.write_text(json.dumps(norm_req, ensure_ascii=False, indent=2) + "\n")
    res_path.write_text(json.dumps(norm_res, ensure_ascii=False, indent=2) + "\n")
    return {
        "run_id": run_id, "prompt": PROMPT, "session_id": session_id,
        "available_tools": json.dumps([t.get("name") for t in json.loads(traces[0]["request_body_redacted"]).get("chatRequest", {}).get("tools", [])]) if traces else "[]",
        "tool_calls": json.dumps(redact(calls), ensure_ascii=False), "mock_captured_calls": json.dumps(redact(captured), ensure_ascii=False),
        "expected_arguments_match": arg_match, "mutations": mutations, "output": redact(final_text), "status": status,
        "provider_request_ids": ";".join(ids), "raw_request": ";".join(f"{p}#request" for p in raw_files),
        "raw_response": ";".join(f"{p}#response" for p in raw_files),
        "normalized_request": str(req_path.relative_to(PILOT)), "normalized_response": str(res_path.relative_to(PILOT)),
    }


def main():
    fields = ["run_id", "prompt", "session_id", "available_tools", "tool_calls", "mock_captured_calls",
              "expected_arguments_match", "mutations", "output", "status", "provider_request_ids",
              "raw_request", "raw_response", "normalized_request", "normalized_response"]
    schedule = list(range(1, REPEATS + 1))
    random.Random(SEED).shuffle(schedule)
    ledger = PILOT / "pilot-ledger.csv"
    with ledger.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for i, repeat in enumerate(schedule, 1):
            row = run_one(repeat)
            writer.writerow(row)
            handle.flush()
            print(f"{i}/{REPEATS} {row['run_id']} {row['status']} captured={len(json.loads(row['mock_captured_calls']))} args_match={row['expected_arguments_match']}", flush=True)


if __name__ == "__main__":
    main()
