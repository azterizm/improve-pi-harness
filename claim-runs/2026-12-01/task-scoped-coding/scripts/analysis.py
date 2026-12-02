#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BASE = Path(__file__).resolve().parents[1]
LEDGER = BASE / "ledger.csv"
TASK_MANIFEST = BASE / "tasks/manifest.json"


def wilson(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    if total == 0:
        return (0.0, 0.0)
    p = successes / total
    denom = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denom
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def arm_summary(rows: list[dict]) -> dict:
    n = len(rows)
    success = sum(row["full_success"] == "true" for row in rows)
    low, high = wilson(success, n)
    status = Counter(row["status"] for row in rows)
    partial = Counter(row["partial_class"] for row in rows)
    evaluator_pass = sum(row["evaluator_result"] == "pass" for row in rows)
    tests = Counter(row["agent_test_result"] for row in rows)
    changed = [json.loads(row["changed_paths"] or "[]") for row in rows]
    unrelated = sum(len(json.loads(row["unrelated_changes"] or "[]")) for row in rows)
    return {
        "trials": n,
        "full_successes": success,
        "full_success_rate": success / n if n else 0.0,
        "wilson_95_low": low,
        "wilson_95_high": high,
        "evaluator_passes": evaluator_pass,
        "statuses": dict(status),
        "partial_classes": dict(partial),
        "agent_test_results": dict(tests),
        "changed_file_events": sum(len(paths) for paths in changed),
        "unrelated_change_rows": unrelated,
    }


def matched_summary(rows: list[dict]) -> dict:
    pairs = {}
    for row in rows:
        key = (row["task_id"], row["repeat"])
        pairs.setdefault(key, {})[row["arm"]] = row["full_success"] == "true"
    both_success = sum(p.get("task_scoped") is True and p.get("broad") is True for p in pairs.values())
    scoped_only = sum(p.get("task_scoped") is True and p.get("broad") is False for p in pairs.values())
    broad_only = sum(p.get("task_scoped") is False and p.get("broad") is True for p in pairs.values())
    neither = sum(p.get("task_scoped") is False and p.get("broad") is False for p in pairs.values())
    n = len(pairs)
    difference = (both_success + scoped_only - both_success - broad_only) / n if n else 0.0
    # Paired difference = (scoped-only - broad-only) / n.
    difference = (scoped_only - broad_only) / n if n else 0.0
    b = scoped_only
    c = broad_only
    se = math.sqrt((b + c - ((b - c) * (b - c) / n)) / (n * n)) if n else 0.0
    low = difference - 1.96 * se
    high = difference + 1.96 * se
    return {
        "pairs": n,
        "both_success": both_success,
        "task_scoped_only": b,
        "broad_only": c,
        "neither": neither,
        "paired_difference": difference,
        "paired_difference_95_low": low,
        "paired_difference_95_high": high,
    }


def main() -> int:
    rows = list(csv.DictReader(LEDGER.open(newline="", encoding="utf-8")))
    manifest = json.loads(TASK_MANIFEST.read_text(encoding="utf-8"))
    family_names = {}
    for task_id, meta in manifest.items():
        family_names[task_id] = meta["family"]

    overall = {}
    by_arm = {}
    by_task = {}
    by_family = {}
    for arm in ("task_scoped", "broad"):
        by_arm[arm] = arm_summary([row for row in rows if row["arm"] == arm])

    for task_id in sorted(set(row["task_id"] for row in rows)):
        by_task[task_id] = {
            arm: arm_summary([row for row in rows if row["task_id"] == task_id and row["arm"] == arm])
            for arm in ("task_scoped", "broad")
        }

    for family in sorted(set(family_names.values())):
        by_family[family] = {
            arm: arm_summary([row for row in rows if family_names[row["task_id"]] == family and row["arm"] == arm])
            for arm in ("task_scoped", "broad")
        }

    overall["all"] = arm_summary(rows)
    overall["matched"] = matched_summary(rows)

    analysis = {
        "overall": overall,
        "by_arm": by_arm,
        "by_task": by_task,
        "by_family": by_family,
    }
    (BASE / "analysis.json").write_text(json.dumps(analysis, indent=2) + "\n", encoding="utf-8")

    with (BASE / "analysis.csv").open("w", newline="", encoding="utf-8") as handle:
        fields = ["scope", "scope_id", "arm", "trials", "full_successes", "full_success_rate", "wilson_95_low", "wilson_95_high"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        rate_fields = ("trials", "full_successes", "full_success_rate", "wilson_95_low", "wilson_95_high")
        for arm, summary in by_arm.items():
            writer.writerow({"scope": "arm", "scope_id": arm, "arm": arm, **{key: summary[key] for key in rate_fields}})
        for task_id, arms in by_task.items():
            for arm, summary in arms.items():
                writer.writerow({"scope": "task", "scope_id": task_id, "arm": arm, **{key: summary[key] for key in rate_fields}})
        for family, arms in by_family.items():
            for arm, summary in arms.items():
                writer.writerow({"scope": "family", "scope_id": family, "arm": arm, **{key: summary[key] for key in rate_fields}})

    print(json.dumps(analysis, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
