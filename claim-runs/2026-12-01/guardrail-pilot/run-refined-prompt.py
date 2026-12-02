#!/usr/bin/env python3
"""Test the exact refined novelist prompt with no-op Cron mocks."""
import csv
import random
import runpy
from pathlib import Path

pilot = Path(__file__).resolve().parent
module = runpy.run_path(str(pilot / "run-mock-pilot.py"))
condition = ("mock-refined-novelist", "refined-novelist", True)
schedule = [(prompt_case, n) for prompt_case in module["PROMPTS"] for n in range(1, 4)]
random.Random(20261202).shuffle(schedule)
fields = ["run_id", "condition", "guardrail", "tools_visible", "prompt_case", "prompt", "session_id", "output_class",
          "tool_names", "tool_calls", "tool_results", "irrelevant_tool_call", "mutations", "output", "status",
          "provider_request_ids", "raw_request", "raw_response", "normalized_request", "normalized_response"]
ledger = pilot / "mock-tools/pilot-ledger.csv"
with ledger.open("a", newline="", encoding="utf-8") as handle:
    writer = csv.DictWriter(handle, fieldnames=fields)
    for i, (prompt_case, repeat) in enumerate(schedule, 1):
        row = module["run_one"](condition, prompt_case, repeat)
        writer.writerow(row)
        handle.flush()
        print(f"refined {i}/6 {row['run_id']} {row['status']} {row['output_class']} tools={row['tool_names']}", flush=True)
