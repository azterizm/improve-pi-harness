#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BASE = Path(__file__).resolve().parents[1]
TASKS = BASE / "tasks"
SCHEDULE = BASE / "schedule.csv"
SEED = 20261201

ALLOWLISTS = {
    "targeted_edit": ["read", "edit", "bash"],
    "test_work": ["read", "edit", "bash"],
    "diagnose_fix": ["read", "grep", "find", "edit", "bash"],
    "multi_file_feature": ["read", "grep", "find", "edit", "write", "bash"],
}
BROAD = ["read", "grep", "find", "ls", "edit", "write", "bash"]


def main() -> int:
    phase = sys.argv[1] if len(sys.argv) == 2 else "pilot"
    if phase not in ("pilot", "main"):
        print("usage: make_schedule.py pilot|main")
        return 2
    repeats = 2 if phase == "pilot" else 5
    manifest = json.loads((TASKS / "manifest.json").read_text())
    rng = random.Random(SEED)
    pairs = [(task_id, repeat) for task_id in sorted(manifest) for repeat in range(1, repeats + 1)]
    rng.shuffle(pairs)
    rows = []
    order = 1
    for task_id, repeat in pairs:
        family = manifest[task_id]["family"]
        arms = ["task_scoped", "broad"]
        rng.shuffle(arms)
        for arm in arms:
            tools = BROAD if arm == "broad" else ALLOWLISTS[family]
            rows.append({
                "order": order,
                "run_id": f"tsc-{task_id.lower()}-{arm}-{repeat:02d}",
                "task_id": task_id,
                "repeat": repeat,
                "arm": arm,
                "tool_manifest": ";".join(tools),
            })
            order += 1
    fields = ["order", "run_id", "task_id", "repeat", "arm", "tool_manifest"]
    with SCHEDULE.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{phase.upper()} schedule: {len(rows)} rows; seed={SEED}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
