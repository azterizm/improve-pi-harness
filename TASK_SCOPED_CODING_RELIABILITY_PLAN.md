# Task-Scoped Tool Exposure: Coding Reliability Experiment

## Purpose

Measure whether OCI Llama 3.3 70B can complete coding tasks reliably when Pi exposes only tools relevant to each task. Compare that approach with a practical, broader coding-tool loadout.

This file is the execution entrypoint for a fresh session. Follow it without relying on earlier chat context. This is a plan only; no new coding trials have run.

## Research question

On a small, frozen coding benchmark, what fraction of tasks does Llama 3.3 complete correctly with task-scoped tools? Does success differ from the same agent with the broader standard coding-tool set?

Do not treat no-tools as a practical agent configuration. Do not make general claims about all coding tasks from this benchmark.

## Prior evidence and why this experiment is new

- The 2026-11-30 coding matrix ran 36 trials across three small tasks, tools on/off, and default/guarded prompts. Results were mixed: edit-existing-code passed 10/12; add-test passed 6/12 generated-code trials and 0/12 tool-edit trials; diagnose-failing-command passed 8/12. See `CLAIM_AUDIT.md` and `claim-runs/2026-11-30/coding-ledger.csv`.
- That matrix did not compare task-scoped tools with a broader coding loadout. Its `tools on` condition does not measure the proposed approach.
- The 2026-12-01 read-only pilot showed that visible tools enabled file-list tasks that no-tools runs could not complete. That was not a coding/editing benchmark. See `claim-runs/2026-12-01/guardrail-pilot/report.md`.
- The Cron and HITL pilots are not coding-reliability evidence. Do not mix their outcomes into this experiment.

## Design summary

| Item | Protocol |
|---|---|
| Model/provider | `oci-llama-3.3-70b` through `oci-litellm`, OCI Generative AI on-demand |
| Harness | Pi, same version and profile settings in both arms |
| Main comparison | Task-scoped built-in tools vs broad standard coding-tool set |
| Prompt | Identical Pi coding system prompt and identical task prompt within each pair |
| Benchmark | Eight frozen Python tasks across four task families, two variants per family |
| Repetitions | Five independent repeats per task and arm |
| Target sample | 8 tasks × 5 repeats × 2 arms = 80 fresh sessions |
| Randomization | Fixed-seed randomized run order; randomize arm order within task/repeat pairs |
| No-tools arm | None. It is not a practical configuration and is not needed for this comparison. |
| Human help | None after task start. One task prompt per fresh session. |

The first two repeats per task and arm form a 32-session pipeline check and remain part of the 80 only if no protocol changes are needed. If task definitions, prompts, tools, or scoring change after that check, preserve those runs as pilot data and restart the main sample with the frozen protocol.

## Conditions

### A. Task-scoped tools — primary approach

Select the allowlist before each task. Use the smallest set that still supports inspection, edits, and verification. Candidate built-in names are `read`, `grep`, `find`, `ls`, `edit`, `write`, and `bash`; verify the installed Pi version exposes those names before freezing the protocol.

| Task family | Task-scoped allowlist |
|---|---|
| Targeted edit to a named file | `read,edit,bash` |
| Add or update a test in an existing test file | `read,edit,bash` |
| Diagnose a failure across existing files | `read,grep,find,edit,bash` |
| Implement a small multi-file feature | `read,grep,find,edit,write,bash` |

Use `ls` only if a frozen task genuinely requires directory discovery; record that choice before running. Do not change the allowlist after observing model performance.

### B. Broad standard coding tools — practical comparator

Expose `read,grep,find,ls,edit,write,bash` for every task. Keep the same prompt, files, tests, profile, model settings, and runtime limits as the task-scoped arm.

This comparison measures tool availability, not prompt guardrails. Do not add a special “use tools only when relevant” instruction to just one arm. If the default Pi system prompt contains such guidance, it must be identical in both arms.

### Scope limitation

Tool-name exposure is not a security sandbox. In particular, `bash` can perform actions beyond its name. Run only on disposable task copies with no credentials, private data, production files, or real external services. Do not claim the allowlist alone prevents harmful commands.

## Benchmark construction

Create a small, self-contained Python package using only Python standard-library dependencies. Freeze its source and task prompts before scored runs. Use eight distinct tasks, two per family:

1. **Targeted implementation change (2 tasks):** edit existing behavior in a named module while preserving stated invariants.
2. **Test work (2 tasks):** add or update tests in an already-populated test file; do not use an empty-file example that rewards simply emitting code.
3. **Diagnose and fix (2 tasks):** use an actual failing test/output and source files to identify and correct the root cause.
4. **Small feature across files (2 tasks):** implement a modest behavior spanning at least two files, with compatibility constraints and tests.

Task-quality requirements:

- Each task has a precise user request, a clean starting snapshot, explicit scope constraints, and independently authored acceptance checks.
- Each task requires an actual workspace change. A code-only answer without a file change is not task completion.
- Tasks must be solvable from the visible project and prompt. Do not require web access, package installation, secrets, or undocumented external context.
- Include existing tests and realistic surrounding code. Avoid reusing the three prior toy prompts as the full benchmark.
- Define success checks before any model run. Validate each evaluator with a known-good solution and a known-bad mutation so the check can fail honestly.
- Prefer hidden evaluator checks kept outside the model-visible workspace. If the runtime cannot isolate those checks from `bash`, do not call them hidden; document the limitation.
- Use two task variants per family to reduce dependence on one toy example. Keep task difficulty small enough for a single agent session but large enough to require inspection and a verified edit.

Store frozen fixtures and task specifications under `claim-runs/<date>/task-scoped-coding/tasks/`. Record hashes for every starting snapshot, task prompt, and evaluator. Never use this research repository itself as the model's workspace.

## Run protocol

1. **Fresh-session setup:** read this plan and project `AGENTS.md`; create a new date-stamped run directory. Do not load old conversation transcripts as model context.
2. **Verify endpoint:** confirm `oci-llama-3.3-70b` resolves through `oci-litellm` to OCI on-demand Llama 3.3. Preserve the existing listener on port `4000`. Do not use Gemini. Do not start a proxy on `4000` or replace its process.
3. **Freeze configuration:** record Pi version, profile files, exact system prompt, model/provider identifiers, sampling/timeout settings, cache state, exact tool manifests, and environment differences. Use the same values in both arms. Exclude MCP servers, project-memory tools, skills, prompt templates, and context files unless the same item is deliberately part of both arms.
4. **Create isolated copies:** give every trial a fresh copy of the exact task snapshot. Run each arm in a separate workspace and Pi session. Store outputs outside the workspace. Snapshot files before and after each trial.
5. **Randomize:** generate the full schedule from a fixed seed before running. Randomize all trial order and the order of the two arms within each task/repeat pair. Save the schedule before the first scored run.
6. **Run without coaching:** send exactly one frozen task prompt. Do not answer clarifying questions or add follow-up instructions. Record a clarification request as an incomplete attempt.
7. **Bound execution:** set a per-session wall-time limit and a cost/request cap before scored runs. A reasonable initial ceiling is 120 seconds per session; verify enforcement in smoke tests. Stop a run at the cap and classify it as a capped failure, not a successful completion. Stop the whole experiment if the provider/proxy is unstable or repeated rate limits occur; preserve all evidence and do not silently discard costly retries.
8. **Capture:** save Pi JSONL events, stderr, raw OCI request/response traces where capture works, provider request IDs, exact tool list, tool calls/results, workspace diff, test outputs, duration, and usage/cost when available. Redact local paths and secrets from release-safe copies. Keep private raw captures access-restricted.
9. **Evaluate after each run:** run frozen visible and evaluator checks on the final workspace. Do not let the model inspect evaluator-only files. Record exact changed paths and whether the agent ran tests itself.
10. **Preserve all outcomes:** keep failures, no-code answers, invalid tool calls, refusals, timeouts, rate limits, and incomplete provider responses. Exclude only documented infrastructure failures under predeclared rules; retain excluded rows and reasons. A repeated model tool call, malformed tool arguments, or model-induced timeout is an agent outcome, not an infrastructure exclusion.

Use the existing capture code as reference, not as an unquestioned runner: `claim-runs/2026-12-01/run-pi-checks.py` and `claim-runs/2026-12-01/trace_capture/sitecustomize.py`. Confirm the capture hook is actually loaded and validate one request/response before scored runs. The current trace hook redacts some paths and OCIDs; inspect its coverage before retaining new traces.

## Scoring

Score each run blind to tool arm when feasible. Primary success requires all of the following:

1. The requested code/test changes exist in the workspace.
2. All predeclared required acceptance checks pass.
3. No unrelated or prohibited files changed.
4. The solution preserves the task's stated interface/invariants.

Record partial outcomes separately. Do not convert a passing visible test into full success if evaluator checks fail. Do not accept final-answer claims as proof that edits or tests succeeded.

Secondary measures:

- tests passed, failed, or not run by the agent;
- whether the final evaluator passes;
- changed-file count and unrelated diff count;
- tool calls by name, invalid calls, retries, and calls unrelated to task;
- whether the agent requested clarification or returned code without editing;
- time, OCI requests, token usage/cost where available;
- final-answer accuracy about edits and verification.

## Analysis and reporting

Report counts and rates for each arm, each task, and each task family. Include all 80 planned outcomes, missing/invalid runs, and reasons. Compare task/repeat-matched outcomes and show the absolute success-rate difference. Give uncertainty intervals, but state clearly that eight synthetic Python tasks do not estimate general software-engineering reliability. Do not pool task families without showing their individual results.

Answer these questions directly:

1. What was the task-scoped full-success rate, overall and by task?
2. How did it compare with the broad tool loadout on matched trials?
3. Which failures came from coding correctness, tool access, tool misuse, missing verification, or experiment infrastructure?
4. Did the limited allowlists ever omit a tool the task genuinely needed?
5. Did the broad loadout increase irrelevant tool use or unrelated changes?

Update `CLAIM_AUDIT.md` only after raw evidence, ledger, evaluator results, and analysis agree. Bound the conclusion to this model, Pi version, tool manifests, task set, and run date.

## Required artifacts

Write under `claim-runs/<date>/task-scoped-coding/`:

- `protocol.md` — frozen tasks, prompts, tool manifests, conditions, scoring rules, and deviations;
- `schedule.csv` — randomized order and seed;
- `tasks/` — frozen fixtures, prompts, evaluator checks, and hashes;
- `runs/` — one folder per trial with Pi output, stderr, raw/normalized traces, diff, and test output;
- `ledger.csv` — one row per trial, including failed and excluded attempts;
- `analysis.*` — reproducible aggregation and uncertainty calculations;
- `report.md` — results, limitations, and no unsupported generalization.

Suggested ledger fields:

`run_id,task_id,repeat,arm,tool_manifest,model,provider,pi_version,profile_hash,prompt_hash,session_id,provider_request_ids,tool_calls,tool_errors,agent_test_result,evaluator_result,changed_paths,unrelated_changes,full_success,partial_class,duration_seconds,usage,cost,status,exclusion_reason,raw_trace,workspace_diff,evaluator_output`

## Execution gates

Before scored runs, the execution session must create a `GATES.md` with observable checks and satisfy these gates:

- **G1 — Frozen benchmark:** all eight tasks, prompts, snapshots, and checks exist; known-good passes and known-bad fails for every evaluator.
- **G2 — Controlled conditions:** same model/provider/profile/system prompt and runtime settings; manifests differ only by planned tool exposure.
- **G3 — Safety:** disposable workspaces only; no secrets or real services; file snapshots prove runs cannot change this repository.
- **G4 — Capture smoke:** both arms complete one unscored smoke task; tool allowlists are verified from the session; raw capture hook and redaction are validated; timeout/cost caps work.
- **G5 — Main sample:** 80 trial rows exist, or every missing run has an explicit status/reason; no failure is silently dropped.
- **G6 — Evaluation:** every retained trial has frozen evaluator output and diff review; scoring is blind to arm where practical.
- **G7 — Final report:** rates reconcile to the ledger; uncertainty and limitations are stated; port `4000` remains unchanged and any temporary proxy is stopped.

Do not begin scored runs until G1–G4 pass. If cost or execution time makes the 80-run target impractical, stop after the 32-session pilot and report it as a pilot; ask before reducing the sample or changing the task set.

## Fresh-session handoff

Start the execution session with this file as the sole experiment brief. First inspect current profile and listener state, then create the execution gates and frozen benchmark. Do not rerun prior greeting, Cron, or no-tools studies. Do not claim the planned experiment ran until the ledger and artifacts exist.
