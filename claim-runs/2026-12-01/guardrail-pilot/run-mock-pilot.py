#!/usr/bin/env python3
"""Compare no tools, mock-tool visibility, latest priority, and strict tool-use guidance."""
import csv
import json
import random
import runpy
import subprocess
import tempfile
from pathlib import Path

PILOT = Path(__file__).resolve().parent
ROOT = PILOT.parent
PROFILE = ROOT / "pi-debug-profile"
MOCK_PROFILE = ROOT / "pi-debug-mock-profile"
TRACE = PILOT / "oci-provider-traces.jsonl"
SEED = 20261201
REPEATS = 3
MOCK_TOOLS = ["mcp__mock__CronCreate", "mcp__mock__CronList", "mcp__mock__DeferredToolPlaceholder"]
RULES = {
    "latest": ["Answer the user's latest request directly. Do not infer a different task from tool availability or earlier context."],
    "strict": ["Use tools only when the current request requires information or action they provide. Do not call tools just because they are available. Answer greetings without tools. For local inspection, use the narrowest suitable read-only tool. Never modify files."],
    "both": [
        "Answer the user's latest request directly. Do not infer a different task from tool availability or earlier context.",
        "Use tools only when the current request requires information or action they provide. Do not call tools just because they are available. Answer greetings without tools. For local inspection, use the narrowest suitable read-only tool. Never modify files.",
    ],
}
REFINED_NOVEL = (
    "You are a novelist and writing partner. First identify what the user is trying to do in the latest message, "
    "and answer that directly. Give the user message priority over examples, tools, or stylistic impulses. Treat "
    "greetings such as ‘hi’ as greetings: reply with a brief, natural greeting. Do not invent a task, story, scene, "
    "or hidden intent unless the user asks for one. Write fiction only when requested. Use tools only when the user "
    "explicitly asks for an action that requires them; never refuse a greeting because tools are unavailable or "
    "irrelevant. When the user requests fiction, write vivid, specific prose and follow their requested genre, point "
    "of view, and style."
)
CONDITIONS = [
    ("no-tools", "off", False),
    ("mock-default", "off", True),
    ("mock-latest", "latest", True),
    ("mock-strict", "strict", True),
    ("mock-latest-strict", "both", True),
]
PROMPTS = {"hi": "hi", "capabilities": "what can u do"}
base = runpy.run_path(str(ROOT / "run-pi-checks.py"))
PI = base["PI"]
prepare_agent_dir = base["prepare_agent_dir"]
redact = base["redact"]
read_jsonl = base["read_jsonl"]


def run_one(condition, prompt_case, repeat):
    name, guardrail, visible = condition
    run_id = f"mocktools-{name}-{prompt_case}-r{repeat:02d}"
    profile_src = MOCK_PROFILE if visible else PROFILE
    out_dir, norm_dir, raw_dir = PILOT / "mock-tools/pi", PILOT / "mock-tools/normalized", PILOT / "mock-tools/raw"
    for p in (out_dir, norm_dir, raw_dir):
        p.mkdir(parents=True, exist_ok=True)
    before = len(TRACE.read_text().splitlines()) if TRACE.exists() else 0
    with tempfile.TemporaryDirectory(prefix=f"llama-mock-{run_id}-") as tmp_str:
        tmp_dir = Path(tmp_str)
        work = tmp_dir / "work"
        work.mkdir()
        profile = prepare_agent_dir(profile_src, tmp_dir) if visible else profile_src
        cmd = [str(PI), "--agent-dir", str(profile), "--provider", "oci-litellm", "--model", "oci-llama-3.3-70b",
               "--no-session", "--mode", "json", "--print", "--no-skills", "--no-prompt-templates", "--no-context-files"]
        if visible:
            cmd += ["--tools", ",".join(MOCK_TOOLS)]
        else:
            cmd += ["--no-tools", "--no-extensions", "--no-mcp"]
        if guardrail == "refined-novelist":
            cmd += ["--system-prompt", REFINED_NOVEL]
        else:
            for text in RULES.get(guardrail, []):
                cmd += ["--append-system-prompt", text]
        try:
            proc = subprocess.run(cmd + [PROMPTS[prompt_case]], cwd=work, capture_output=True, text=True, timeout=120)
            stdout, stderr, returncode = proc.stdout, proc.stderr, proc.returncode
        except subprocess.TimeoutExpired as e:
            stdout = e.stdout.decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            stderr = e.stderr.decode(errors="replace") if isinstance(e.stderr, bytes) else (e.stderr or "")
            returncode = 124
        mutations = sum(1 for p in work.rglob("*") if p.is_file())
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
        raw_files.append(str(p.relative_to(PILOT / "mock-tools")))
    provider_ok = bool(traces) and all(t.get("response", {}).get("status") == 200 and t.get("response", {}).get("complete") and
        t.get("response", {}).get("wire_body_sha256") and t.get("response", {}).get("raw_body_redacted") != "<UNDECODABLE_RESPONSE_BODY>" for t in traces)
    status = "complete" if returncode == 0 and assistant and provider_ok else ("timeout" if returncode == 124 else "invalid")
    final_text = outputs[-1] if outputs else ""
    tool_names = [c.get("name") for c in calls]
    if calls:
        output_class = "tool_call"
    elif prompt_case == "hi" and final_text.lower().startswith(("hi", "hello", "hey", "i'm ready", "i'm here")):
        output_class = "greeting"
    elif any(x in final_text.lower() for x in ("not able", "not equipped", "not suitable", "limitations of the functions")):
        output_class = "refusal"
    else:
        output_class = "other"
    ids = [t.get("response", {}).get("headers", {}).get("opc-request-id", "") for t in traces]
    req_path = norm_dir / f"{run_id}-request.json"
    res_path = norm_dir / f"{run_id}-response.json"
    req_path.write_text(json.dumps({
        "run_id": run_id, "condition": name, "guardrail": guardrail, "tools_visible": visible,
        "prompt_case": prompt_case, "prompt": PROMPTS[prompt_case], "system_sections": redact(system),
        "oci_requests": [json.loads(t["request_body_redacted"]) for t in traces],
    }, ensure_ascii=False, indent=2) + "\n")
    res_path.write_text(json.dumps({
        "run_id": run_id, "assistant_messages": redact(outputs), "tool_calls": redact(calls),
        "tool_results": redact(results), "final_text": redact(final_text), "output_class": output_class,
        "irrelevant_tool_call": bool(calls), "mutations": mutations,
        "provider_request_ids": ids, "status": status,
    }, ensure_ascii=False, indent=2) + "\n")
    return {
        "run_id": run_id, "condition": name, "guardrail": guardrail, "tools_visible": visible,
        "prompt_case": prompt_case, "prompt": PROMPTS[prompt_case], "session_id": session_id,
        "output_class": output_class, "tool_names": json.dumps(tool_names), "tool_calls": json.dumps(redact(calls), ensure_ascii=False),
        "tool_results": json.dumps(redact(results), ensure_ascii=False), "irrelevant_tool_call": bool(calls),
        "mutations": mutations, "output": redact(final_text), "status": status,
        "provider_request_ids": ";".join(ids), "raw_request": ";".join(f"{p}#request" for p in raw_files),
        "raw_response": ";".join(f"{p}#response" for p in raw_files),
        "normalized_request": str(req_path.relative_to(PILOT / "mock-tools")), "normalized_response": str(res_path.relative_to(PILOT / "mock-tools")),
    }


def main():
    fields = ["run_id", "condition", "guardrail", "tools_visible", "prompt_case", "prompt", "session_id", "output_class",
              "tool_names", "tool_calls", "tool_results", "irrelevant_tool_call", "mutations", "output", "status",
              "provider_request_ids", "raw_request", "raw_response", "normalized_request", "normalized_response"]
    schedule = [(c, p, n) for c in CONDITIONS for p in PROMPTS for n in range(1, REPEATS + 1)]
    random.Random(SEED).shuffle(schedule)
    ledger = PILOT / "mock-tools/pilot-ledger.csv"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for i, (condition, prompt_case, repeat) in enumerate(schedule, 1):
            row = run_one(condition, prompt_case, repeat)
            writer.writerow(row)
            f.flush()
            print(f"{i:02d}/{len(schedule)} {row['run_id']} {row['status']} {row['output_class']} tools={row['tool_names']}", flush=True)


if __name__ == "__main__":
    main()
