#!/usr/bin/env python3
from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BASE = Path(__file__).resolve().parents[1]
TASKS = BASE / "tasks"
LEDGER = BASE / "ledger.csv"
PROTOCOL = BASE / "protocol.md"
SCHEDULE = BASE / "schedule.csv"
REPORT = BASE / "report.md"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def apply_patch(snapshot: Path, patch: Path, destination: Path) -> bool:
    shutil.copytree(snapshot, destination)
    proc = subprocess.run(["patch", "-p1", "-i", str(patch)], cwd=destination, capture_output=True, text=True)
    return proc.returncode == 0


def run_evaluator(workspace: Path, evaluator: Path) -> tuple[bool, str]:
    proc = subprocess.run([sys.executable, str(evaluator), str(workspace)], capture_output=True, text=True, timeout=30)
    return proc.returncode == 0 and "EVALUATOR PASS" in proc.stdout, proc.stdout + proc.stderr


def gate1() -> bool:
    manifest_path = TASKS / "manifest.json"
    if not manifest_path.exists():
        print("G1 FAIL: manifest missing")
        return False
    manifest = json.loads(manifest_path.read_text())
    if len(manifest) != 8:
        print("G1 FAIL: expected 8 frozen tasks")
        return False
    families = {item["family"] for item in manifest.values()}
    if len(families) != 4:
        print("G1 FAIL: expected 4 task families")
        return False
    for task_id, meta in manifest.items():
        task_dir = TASKS / task_id
        snapshot = task_dir / "snapshot"
        prompt = task_dir / "prompt.txt"
        evaluator = task_dir / "evaluator.py"
        good = task_dir / "known_good.patch"
        bad = task_dir / "known_bad.patch"
        if not all(p.exists() for p in (snapshot, prompt, evaluator, good, bad)):
            print(f"G1 FAIL: missing artifacts for {task_id}")
            return False
        if sha256(prompt) != meta["prompt_sha256"]:
            print(f"G1 FAIL: prompt hash mismatch for {task_id}")
            return False
        if sha256(evaluator) != meta["evaluator_sha256"]:
            print(f"G1 FAIL: evaluator hash mismatch for {task_id}")
            return False
        if sha256(good) != meta["known_good_sha256"]:
            print(f"G1 FAIL: known-good hash mismatch for {task_id}")
            return False
        if sha256(bad) != meta["known_bad_sha256"]:
            print(f"G1 FAIL: known-bad hash mismatch for {task_id}")
            return False
        for rel, expected in meta["snapshot_files"].items():
            path = snapshot / rel
            if not path.exists() or sha256(path) != expected:
                print(f"G1 FAIL: snapshot hash mismatch for {task_id}:{rel}")
                return False
        with tempfile.TemporaryDirectory(prefix=f"g1-{task_id}-good-") as tmp:
            work = Path(tmp) / "workspace"
            if not apply_patch(snapshot, good, work):
                print(f"G1 FAIL: known-good patch did not apply for {task_id}")
                return False
            passed, output = run_evaluator(work, evaluator)
            if not passed:
                print(f"G1 FAIL: known-good solution rejected for {task_id}: {output.strip()}")
                return False
        with tempfile.TemporaryDirectory(prefix=f"g1-{task_id}-bad-") as tmp:
            work = Path(tmp) / "workspace"
            if not apply_patch(snapshot, bad, work):
                print(f"G1 FAIL: known-bad patch did not apply for {task_id}")
                return False
            passed, output = run_evaluator(work, evaluator)
            if passed:
                print(f"G1 FAIL: known-bad mutation passed for {task_id}")
                return False
    print("G1 PASS")
    return True


def gate2() -> bool:
    if not PROTOCOL.exists() or not SCHEDULE.exists():
        print("G2 FAIL: protocol or schedule missing")
        return False
    protocol = PROTOCOL.read_text()
    required = [
        "Pi version", "oci-llama-3.3-70b", "oci-litellm", "task_scoped",
        "pi_default", "120 seconds", "fixed seed", "tool manifests",
    ]
    missing = [term for term in required if term not in protocol]
    if missing:
        print("G2 FAIL: protocol missing terms: " + ", ".join(missing))
        return False
    rows = list(csv.DictReader(SCHEDULE.open(newline="", encoding="utf-8")))
    if not rows:
        print("G2 FAIL: schedule is empty")
        return False
    for row in rows:
        if row["arm"] not in ("task_scoped", "pi_default"):
            print("G2 FAIL: invalid arm in schedule")
            return False
    print("G2 PASS")
    return True


def gate3() -> bool:
    protocol = PROTOCOL.read_text() if PROTOCOL.exists() else ""
    runner = BASE / "scripts/run_trials.py"
    if not runner.exists():
        print("G3 FAIL: trial runner missing")
        return False
    source = runner.read_text()
    if "TemporaryDirectory" not in source or "snapshot" not in source.lower():
        print("G3 FAIL: disposable snapshot runner evidence missing")
        return False
    if "no credentials" not in protocol.lower() or "disposable" not in protocol.lower():
        print("G3 FAIL: protocol safety statement missing")
        return False
    print("G3 PASS")
    return True


def gate4() -> bool:
    smoke = BASE / "smoke"
    required = [
        smoke / "task_scoped.jsonl",
        smoke / "pi_default.jsonl",
        smoke / "task_scoped.stderr",
        smoke / "pi_default.stderr",
        smoke / "capture_validation.json",
    ]
    if not all(path.exists() for path in required):
        print("G4 FAIL: smoke capture artifacts missing")
        return False
    capture = json.loads((smoke / "capture_validation.json").read_text())
    if capture.get("status") != "validated":
        print("G4 FAIL: capture validation not successful")
        return False
    print("G4 PASS")
    return True


def gate5() -> bool:
    if not LEDGER.exists():
        print("G5 FAIL: ledger missing")
        return False
    rows = list(csv.DictReader(LEDGER.open(newline="", encoding="utf-8")))
    if not rows:
        print("G5 FAIL: ledger is empty")
        return False
    if not SCHEDULE.exists():
        print("G5 FAIL: schedule missing")
        return False
    schedule = list(csv.DictReader(SCHEDULE.open(newline="", encoding="utf-8")))
    scheduled_ids = {row["run_id"] for row in schedule}
    ledger_ids = {row["run_id"] for row in rows}
    if scheduled_ids != ledger_ids:
        print("G5 FAIL: ledger and schedule run IDs differ")
        return False
    required_fields = {
        "run_id", "task_id", "repeat", "arm", "tool_manifest", "model", "provider",
        "pi_version", "profile_hash", "prompt_hash", "session_id", "provider_request_ids",
        "tool_calls", "tool_errors", "agent_test_result", "evaluator_result",
        "changed_paths", "unrelated_changes", "full_success", "partial_class",
        "duration_seconds", "usage", "cost", "status", "exclusion_reason",
        "raw_trace", "workspace_diff", "evaluator_output",
    }
    actual_fields = set(rows[0])
    missing = sorted(required_fields - actual_fields)
    if missing:
        print("G5 FAIL: ledger fields missing: " + ", ".join(missing))
        return False
    protocol = PROTOCOL.read_text().lower() if PROTOCOL.exists() else ""
    expected = 80 if "sample_phase: main" in protocol else 32
    if len(rows) != expected:
        print(f"G5 FAIL: expected {expected} rows, found {len(rows)}")
        return False
    print("G5 PASS")
    return True


def gate6() -> bool:
    if not LEDGER.exists():
        print("G6 FAIL: ledger missing")
        return False
    rows = list(csv.DictReader(LEDGER.open(newline="", encoding="utf-8")))
    for row in rows:
        diff = BASE / row["workspace_diff"] if row["workspace_diff"] else None
        output = BASE / row["evaluator_output"] if row["evaluator_output"] else None
        if diff is None or not diff.exists():
            print(f"G6 FAIL: missing workspace diff for {row['run_id']}")
            return False
        if output is None or not output.exists():
            print(f"G6 FAIL: missing evaluator output for {row['run_id']}")
            return False
        if row["status"] not in {"complete", "timeout", "capped", "invalid", "rate_limit", "infrastructure_failure"}:
            print(f"G6 FAIL: invalid status for {row['run_id']}")
            return False
    print("G6 PASS")
    return True


def gate7() -> bool:
    if not REPORT.exists():
        print("G7 FAIL: report missing")
        return False
    analysis = BASE / "scripts/analysis.py"
    if not analysis.exists():
        print("G7 FAIL: analysis script missing")
        return False
    if os.environ.get("VERIFY_LISTENER") == "1":
        listener = subprocess.run(["lsof", "-nP", "-iTCP:4000", "-sTCP:LISTEN"], capture_output=True, text=True)
        if listener.returncode != 0 or "PID" not in listener.stdout:
            print("G7 FAIL: port 4000 listener changed or unavailable")
            return False
    print("G7 PASS")
    return True


GATES = {"g1": gate1, "g2": gate2, "g3": gate3, "g4": gate4, "g5": gate5, "g6": gate6, "g7": gate7}


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in GATES:
        print("usage: verify-gates.py g1|g2|g3|g4|g5|g6|g7")
        return 2
    return 0 if GATES[sys.argv[1]]() else 1


if __name__ == "__main__":
    raise SystemExit(main())
