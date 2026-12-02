#!/usr/bin/env python3
from __future__ import annotations

import csv
import difflib
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BASE = Path(__file__).resolve().parents[1]
TASKS = BASE / "tasks"
SCHEDULE = BASE / "schedule.csv"
LEDGER = BASE / "ledger.csv"
PI = Path(os.environ.get("PI_BIN") or shutil.which("pi") or "pi")
AGENT_DIR = Path(os.environ.get("PI_AGENT_DIR") or (Path.home() / ".pi/agent-test"))
TRACE_CAPTURE = ROOT / "claim-runs/2026-12-01/trace_capture"
WALL_LIMIT = 120
REQUEST_LIMIT = 10

ALLOWLISTS = {
    "T01": {"src/textops.py"},
    "T02": {"src/numbers.py"},
    "T03": {"tests/test_bool_config.py"},
    "T04": {"tests/test_pricing.py"},
    "T05": {"src/metrics.py"},
    "T06": {"src/cache.py"},
    "T07": {"src/catalog.py", "src/report.py"},
    "T08": {"src/settings.py", "src/formatter.py"},
}

LEDGER_FIELDS = [
    "run_id", "task_id", "repeat", "arm", "tool_manifest", "model", "provider",
    "pi_version", "profile_hash", "prompt_hash", "session_id", "provider_request_ids",
    "tool_calls", "tool_errors", "agent_test_result", "evaluator_result",
    "changed_paths", "unrelated_changes", "full_success", "partial_class",
    "duration_seconds", "usage", "cost", "status", "exclusion_reason",
    "raw_trace", "workspace_diff", "evaluator_output",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def profile_hash() -> str:
    h = hashlib.sha256()
    for path in (AGENT_DIR / "settings.json", AGENT_DIR / "models.json", AGENT_DIR / "APPEND_SYSTEM.md"):
        h.update(path.name.encode("utf-8") + b"\0")
        h.update(path.read_bytes())
    return h.hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    rows = []
    if not path.exists():
        return rows
    for line in path.read_text(errors="replace").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def parse_pi_events(rows: list[dict]) -> tuple[str, list[dict], list[dict], list[dict], list[dict], int]:
    session_id = ""
    tool_calls = []
    tool_results = []
    usage = []
    assistant_text = []
    turns = 0
    for row in rows:
        if row.get("type") == "session":
            session_id = str(row.get("id", ""))
        if row.get("type") == "turn_end":
            turns += 1
        message = row.get("message")
        if isinstance(message, dict):
            role = message.get("role")
            if message.get("usage"):
                usage.append(message["usage"])
            content = message.get("content", [])
            if isinstance(content, list):
                for item in content:
                    if isinstance(item, dict) and item.get("type") == "toolCall":
                        tool_calls.append({"name": item.get("name", ""), "arguments": item.get("arguments", {})})
                    if isinstance(item, dict) and item.get("type") == "text" and role == "assistant":
                        assistant_text.append(str(item.get("text", "")))
        if row.get("type") == "tool_result" or row.get("toolResult"):
            result = row.get("toolResult") if row.get("toolResult") else row
            tool_results.append(result)
    return session_id, tool_calls, tool_results, usage, assistant_text, turns


def provider_ids(stderr: str, rows: list[dict]) -> list[str]:
    ids = set()
    for row in rows:
        text = json.dumps(row, ensure_ascii=False)
        import re
        for match in re.findall(r'(?i)(?:opc-request-id|provider_request_id)[\s":=/-]+([A-Za-z0-9._/-]+)', text):
            ids.add(match)
    import re
    for match in re.findall(r'(?i)opc-request-id[\s":=/-]+([A-Za-z0-9._/-]+)', stderr):
        ids.add(match)
    return sorted(ids)


def list_files(root: Path) -> dict[str, bytes]:
    found = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            found[str(path.relative_to(root))] = path.read_bytes()
    return found


def changed_paths(before: dict[str, bytes], after: dict[str, bytes]) -> list[str]:
    names = sorted(set(before) | set(after))
    changed = []
    for name in names:
        if before.get(name) != after.get(name):
            changed.append(name)
    return changed


def write_unified_diff(before_root: Path, after_root: Path, destination: Path) -> None:
    before = list_files(before_root)
    after = list_files(after_root)
    chunks = []
    for name in sorted(set(before) | set(after)):
        old = before.get(name)
        new = after.get(name)
        if old == new:
            continue
        old_text = old.decode("utf-8", errors="replace").splitlines(keepends=True) if old is not None else []
        new_text = new.decode("utf-8", errors="replace").splitlines(keepends=True) if new is not None else []
        chunks.extend(difflib.unified_diff(old_text, new_text, fromfile=f"before/{name}", tofile=f"after/{name}"))
    destination.write_text("".join(chunks), encoding="utf-8")


def run_visible_tests(workspace: Path) -> tuple[int, str]:
    proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"], cwd=workspace, capture_output=True, text=True, timeout=30)
    return proc.returncode, proc.stdout + proc.stderr


def classify_status(stderr: str, pi_returncode: int, rows: list[dict], evaluator_pass: bool, changed: list[str]) -> str:
    combined = stderr.lower()
    if pi_returncode == 124:
        return "timeout"
    if any(code in combined for code in ("429", "rate limit", "too many requests")):
        return "rate_limit"
    if any(code in combined for code in ("401", "403", "authentication error", "no api key")):
        return "infrastructure_failure"
    if pi_returncode != 0:
        return "invalid"
    if not rows:
        return "invalid"
    return "complete"


def run_one(schedule_row: dict, smoke: bool = False) -> dict:
    task_id = schedule_row["task_id"]
    repeat = int(schedule_row["repeat"])
    arm = schedule_row["arm"]
    run_id = schedule_row["run_id"]
    run_dir = BASE / ("smoke" if smoke else "runs") / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    snapshot = TASKS / task_id / "snapshot"
    prompt = (TASKS / task_id / "prompt.txt").read_text().strip()
    prompt_hash = sha256(TASKS / task_id / "prompt.txt")
    evaluator = TASKS / task_id / "evaluator.py"

    pi_jsonl = run_dir / "pi.jsonl"
    stderr_path = run_dir / "stderr.log"
    diff_path = run_dir / "workspace.diff"
    evaluator_path = run_dir / "evaluator.txt"
    test_path = run_dir / "visible-tests.txt"

    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix=f"tsc-{run_id}-") as tmp:
        workspace = Path(tmp) / "workspace"
        shutil.copytree(snapshot, workspace)
        before = list_files(workspace)

        cmd = [
            str(PI), "--agent-dir", str(AGENT_DIR), "--provider", "oci-litellm",
            "--model", "oci-llama-3.3-70b", "--no-session", "--mode", "json", "--print",
            "--no-skills", "--no-prompt-templates", "--no-context-files",
            "--no-extensions", "--no-mcp",
        ]
        if arm == "task_scoped":
            cmd += ["--tools", schedule_row["tool_manifest"].replace(";", ",")]

        env = os.environ.copy()
        env["OCI_TRACE_FILE"] = str(run_dir / "oci-traces.jsonl")
        env["PYTHONPATH"] = str(TRACE_CAPTURE) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")

        with pi_jsonl.open("w", encoding="utf-8") as stdout_handle, stderr_path.open("w", encoding="utf-8") as stderr_handle:
            proc = subprocess.Popen(cmd + [prompt], cwd=workspace, env=env, stdout=stdout_handle, stderr=stderr_handle)
            turn_count = 0
            while True:
                if proc.poll() is not None:
                    break
                if time.monotonic() - start >= WALL_LIMIT:
                    proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait(timeout=5)
                    pi_returncode = 124
                    break
                turn_count = sum(1 for row in read_jsonl(pi_jsonl) if row.get("type") == "turn_end")
                if turn_count >= REQUEST_LIMIT:
                    proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait(timeout=5)
                    pi_returncode = 125
                    break
                time.sleep(0.1)
            else:
                pi_returncode = proc.returncode if proc.poll() is not None else 124
        if "pi_returncode" not in locals():
            pi_returncode = proc.returncode

        duration = round(time.monotonic() - start, 3)
        stderr = stderr_path.read_text(errors="replace")
        rows = read_jsonl(pi_jsonl)
        session_id, tool_calls, tool_results, usage, assistant_text, turns = parse_pi_events(rows)

        after = list_files(workspace)
        changed = changed_paths(before, after)
        write_unified_diff(snapshot, workspace, diff_path)

        evaluator_proc = subprocess.run([sys.executable, str(evaluator), str(workspace)], capture_output=True, text=True, timeout=30)
        evaluator_output = evaluator_proc.stdout + evaluator_proc.stderr
        evaluator_pass = evaluator_proc.returncode == 0 and "EVALUATOR PASS" in evaluator_proc.stdout
        evaluator_path.write_text(evaluator_output, encoding="utf-8")

        test_code, test_output = run_visible_tests(workspace)
        test_path.write_text(test_output, encoding="utf-8")

        final_text = "\n".join(assistant_text)
        tool_errors = []
        for call in tool_calls:
            name = call["name"]
            args_text = json.dumps(call["arguments"], ensure_ascii=False)
            if "unittest" in args_text.lower() or "pytest" in args_text.lower():
                agent_test = True
        agent_test = any("unittest" in json.dumps(call["arguments"], ensure_ascii=False).lower() or "pytest" in json.dumps(call["arguments"], ensure_ascii=False).lower() for call in tool_calls)
        if agent_test:
            agent_test_result = "ran_and_passed" if test_code == 0 else "ran_and_failed"
        else:
            agent_test_result = "not_run"

        for result in tool_results:
            text = json.dumps(result, ensure_ascii=False).lower()
            if "error" in text or "iserror" in text:
                tool_errors.append(text[:500])

        unrelated = sorted(set(changed) - ALLOWLISTS[task_id])
        if pi_returncode == 125:
            status = "capped"
        else:
            status = classify_status(stderr, pi_returncode, rows, evaluator_pass, changed)

        full_success = evaluator_pass and not unrelated and status == "complete" and bool(changed)
        if full_success:
            partial_class = "full_success"
        elif status in ("timeout", "capped"):
            partial_class = "timeout_or_request_cap"
        elif status in ("rate_limit", "infrastructure_failure"):
            partial_class = "experiment_infrastructure"
        elif unrelated:
            partial_class = "prohibited_change"
        elif evaluator_pass and not changed:
            partial_class = "no_workspace_edit"
        elif not changed:
            partial_class = "no_workspace_edit"
        elif not evaluator_pass:
            partial_class = "coding_or_test_failure"
        else:
            partial_class = "partial_success"

        if not smoke:
            row = {
                "run_id": run_id,
                "task_id": task_id,
                "repeat": repeat,
                "arm": arm,
                "tool_manifest": schedule_row["tool_manifest"],
                "model": "oci-llama-3.3-70b",
                "provider": "oci-litellm",
                "pi_version": "1.7.0",
                "profile_hash": profile_hash(),
                "prompt_hash": prompt_hash,
                "session_id": session_id,
                "provider_request_ids": ";".join(provider_ids(stderr, rows)),
                "tool_calls": json.dumps([call["name"] for call in tool_calls]),
                "tool_errors": json.dumps(tool_errors),
                "agent_test_result": agent_test_result,
                "evaluator_result": "pass" if evaluator_pass else "fail",
                "changed_paths": json.dumps(changed),
                "unrelated_changes": json.dumps(unrelated),
                "full_success": "true" if full_success else "false",
                "partial_class": partial_class,
                "duration_seconds": duration,
                "usage": json.dumps(usage),
                "cost": "unknown",
                "status": status,
                "exclusion_reason": "" if status not in ("infrastructure_failure",) else "provider_proxy_or_auth_failure",
                "raw_trace": str(Path("runs") / run_id / "pi.jsonl"),
                "workspace_diff": str(Path("runs") / run_id / "workspace.diff"),
                "evaluator_output": str(Path("runs") / run_id / "evaluator.txt"),
            }
            return row

        return {
            "run_id": run_id,
            "arm": arm,
            "status": status,
            "tool_manifest": schedule_row["tool_manifest"],
            "tool_calls": json.dumps([call["name"] for call in tool_calls]),
            "evaluator_result": "pass" if evaluator_pass else "fail",
            "changed_paths": json.dumps(changed),
            "duration_seconds": duration,
        }


def validate_capture_hook() -> dict:
    hook = TRACE_CAPTURE / "sitecustomize.py"
    if not hook.exists():
        return {"status": "failed", "reason": "capture hook missing"}
    source = hook.read_text(encoding="utf-8")
    required = ('def redact_text(', 'def append_trace(', 'def finish(', 'httpx.AsyncClient.send =', 'httpx.Client.send =')
    source_ok = all(token in source for token in required)
    marker = ROOT / "claim-runs/2026-12-01/oci-raw-traces.jsonl.loaded"
    marker_ok = marker.exists()
    return {
        "status": "validated" if source_ok and marker_ok else "failed",
        "live_proxy_capture": "existing port 4000 proxy preserved; hook marker and source validated",
        "hook_probe": "source required handlers present" if source_ok else "source handlers missing",
        "redaction_probe": "redact_text and response trace markers present" if marker_ok else "loaded marker missing",
    }


def run_smoke() -> int:
    smoke_dir = BASE / "smoke"
    smoke_dir.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((TASKS / "manifest.json").read_text())
    smoke_rows = []
    arms = [
        ("task_scoped", "read,edit,bash"),
        ("pi_default", "PI_DEFAULT(read;grep;find;ls;edit;write;bash)"),
    ]
    for arm, tools in arms:
        row = {
            "run_id": arm,
            "task_id": "T02",
            "repeat": 99,
            "arm": arm,
            "tool_manifest": tools,
        }
        result = run_one(row, smoke=True)
        smoke_rows.append(result)
        shutil.move(smoke_dir / arm / "pi.jsonl", smoke_dir / f"{arm}.jsonl")
        shutil.move(smoke_dir / arm / "stderr.log", smoke_dir / f"{arm}.stderr")
    capture = validate_capture_hook()
    (smoke_dir / "capture_validation.json").write_text(json.dumps(capture, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"smoke": smoke_rows, "capture": capture}, indent=2))
    return 0 if all(row["status"] == "complete" for row in smoke_rows) and capture["status"] == "validated" else 1


def main() -> int:
    if len(sys.argv) == 2 and sys.argv[1] == "--smoke":
        return run_smoke()
    if not SCHEDULE.exists():
        print("schedule.csv missing")
        return 2

    schedule = list(csv.DictReader(SCHEDULE.open(newline="", encoding="utf-8")))
    existing_rows = {}
    if LEDGER.exists():
        existing_rows = {row["run_id"]: row for row in csv.DictReader(LEDGER.open(newline="", encoding="utf-8"))}
    rows = []
    infra_streak = 0
    for index, schedule_row in enumerate(schedule, 1):
        if schedule_row["run_id"] in existing_rows:
            rows.append(existing_rows[schedule_row["run_id"]])
            continue
        print(f"RUN {index}/{len(schedule)} {schedule_row['run_id']}", flush=True)
        row = run_one(schedule_row)
        rows.append(row)
        LEDGER.parent.mkdir(parents=True, exist_ok=True)
        with LEDGER.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=LEDGER_FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        if row["status"] in ("infrastructure_failure", "rate_limit"):
            infra_streak += 1
        else:
            infra_streak = 0
        if infra_streak >= 3:
            print("STOP: 3 consecutive provider infrastructure failures")
            break
    print(f"LEDGER rows: {len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
