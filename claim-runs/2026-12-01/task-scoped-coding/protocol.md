# Task-scoped coding reliability protocol

sample_phase: main

## Scope

Compare Llama 3.3 coding reliability with task-scoped built-in tools versus a broad standard coding-tool loadout. This is a synthetic Python benchmark, not a claim about general software-engineering reliability.

## Frozen setup

- Date: 2026-12-01
- Model: `oci-llama-3.3-70b`
- Provider: `oci-litellm`
- LiteLLM upstream model: OCI on-demand `oci/meta.llama-3.3-70b-instruct`
- Pi version: `1.7.0`
- Agent directory: `<HOME>/.pi/agent-test`
- Settings file SHA-256: `4fed0e78590800c181b8373671f251425b9af7a7328c08feb084588247ebfd26`
- Models file SHA-256: `9513045c3c65189360ce902cb35a590fa11f182eeca62201c41e2d69442b1930`
- APPEND_SYSTEM.md SHA-256: `84ad25e5a429c27f26c2929082bd05819a5007eeec71afdaa76a405d3786bfa6`
- Default Pi system prompt: unchanged inside both arms
- Extensions: disabled with `--no-extensions`
- MCP: disabled with `--no-mcp`
- Skills: disabled with `--no-skills`
- Prompt templates: disabled with `--no-prompt-templates`
- AGENTS/CLAUDE context files: disabled with `--no-context-files`
- Sessions: disabled with `--no-session`
- Output mode: JSON
- Interactive mode: disabled with `--print`
- Wall-time limit: 120 seconds per session
- Provider-request limit: 10 request turns per session
- Cost cap: unavailable as a live API meter; record usage/cost as unknown unless the provider returns a measured value
- Listener: preserve existing LiteLLM listener on port `4000`; do not start or replace a proxy on that port

No-tools arm: omitted. It is not used in this comparison.

## Task and tool protocol

Eight frozen standard-library Python tasks cover four families:

- T01 and T02: targeted edit to a named file
- T03 and T04: add or update tests in an existing test file
- T05 and T06: diagnose and fix an actual failing test
- T07 and T08: implement a small feature across two files

Task-scoped allowlists:

- Targeted edit: `read,edit,bash`
- Test work: `read,edit,bash`
- Diagnose/fix: `read,grep,find,edit,bash`
- Multi-file feature: `read,grep,find,edit,write,bash`

Broad standard coding tools: `read,grep,find,ls,edit,write,bash` for every task.

No task-scoped arm uses `ls`; the task prompts do not require directory discovery. The broad arm includes `ls` only as the practical comparator.

Within each pair, arm order is randomized. Across task/repeat pairs, trial order is randomized with fixed seed `20261201`.

## Pilot and sample

The first two repeats per task and arm form a 32-session pipeline check. They remain part of the final sample only if benchmark, prompts, tools, and scoring remain unchanged after the check.

The planned main sample is 80 fresh sessions: 8 tasks × 5 repeats × 2 arms.

Stop after the 32-session pilot if provider instability or execution cost makes the 80-run target impractical. Preserve the pilot as a report, not as an 80-run claim.

## Isolation and safety

Every trial uses a fresh disposable temporary workspace created by Python `TemporaryDirectory`, copied from the exact starting snapshot. Work is outside the research repository. The starting snapshot is copied before the model begins. Changes are measured after the process exits.

No credentials, private data, production files, or real external services are included in task copies. Allowlisting tools is not represented as a security sandbox. `bash` can perform actions beyond its name, so the workspace isolation and no-network task design are the practical boundaries. Evaluator files remain outside model workspaces in `tasks/<id>/`; the runtime cannot isolate `bash` from parent filesystem paths, so evaluators are not described as a security mechanism or hidden from a model that explicitly searches outside the workspace.

## Frozen artifacts

- `tasks/<id>/snapshot/`: clean starting package and tests
- `tasks/<id>/prompt.txt`: exact task prompt
- `tasks/<id>/evaluator.py`: independent task acceptance check
- `tasks/<id>/known_good.patch`: known-good solution control
- `tasks/<id>/known_bad.patch`: known-bad mutation control
- `tasks/manifest.json`: snapshot and artifact hashes
- `schedule.csv`: fixed-seed trial order

Before scored trials, each evaluator must reject the known-bad mutation and accept the known-good solution. Visible tests are not used as the only proof of success.

## Scoring

Primary full success requires:

1. The requested code/test change exists.
2. The frozen evaluator passes.
3. Only allowed task paths change.
4. Stated interfaces and invariants hold.

The evaluator output and diff review are retained for every trial. Partial outcomes remain in the ledger. Passing a visible test alone is not full success.

Secondary fields include test result, tool calls, tool errors, changed paths, unrelated changes, duration, usage/cost, clarification requests, timeout, invalid tool calls, and final-answer accuracy.

## Capture

For each trial retain Pi JSONL events, stderr, session ID, tool calls/results, workspace diff, evaluator output, visible test output, timestamps, and usage if returned. Raw OCI request/response capture is retained where the existing capture hook is loaded and valid. Existing port `4000` and proxy process remain unchanged.

## Reporting

Report counts and rates overall, by task, and by task family. Include all retained and missing/invalid runs. Matched-trial difference and uncertainty intervals are required. Conclusions are limited to this model, Pi version, tool manifests, synthetic task set, and run date.
