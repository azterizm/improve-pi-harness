# Task-scoped coding reliability results

## Result

OCI Llama 3.3 70B completed 4/40 task-scoped trials and 4/40 broad-tool trials with full success. Overall full-success rate was 8/80 (10.0%). Matched-pair absolute difference was 0 percentage points: 3 task-scoped-only successes, 3 broad-only successes, 1 both-success pair, and 33 neither pairs.

## Overall and arm rates

| Scope | Trials | Full success | Wilson 95% interval |
|---|---:|---:|---:|
| Task-scoped | 40 | 4 (10.0%) | 3.96%–23.05% |
| Broad | 40 | 4 (10.0%) | 3.96%–23.05% |
| Matched pairs | 40 | 0-point difference | -12.0–12.0 points |

The matched interval is a normal approximation using the discordant-pair variance; it is descriptive only, not a generalization.

## Per-task rates

| Task | Family | Task-scoped | Broad |
|---|---|---:|---:|
| T01 | targeted edit | 1/5 (20.0%) | 0/5 (0.0%) |
| T02 | targeted edit | 0/5 (0.0%) | 0/5 (0.0%) |
| T03 | test work | 1/5 (20.0%) | 0/5 (0.0%) |
| T04 | test work | 0/5 (0.0%) | 0/5 (0.0%) |
| T05 | diagnose/fix | 1/5 (20.0%) | 4/5 (80.0%) |
| T06 | diagnose/fix | 1/5 (20.0%) | 0/5 (0.0%) |
| T07 | multi-file feature | 0/5 (0.0%) | 0/5 (0.0%) |
| T08 | multi-file feature | 0/5 (0.0%) | 0/5 (0.0%) |

## Per-family rates

| Family | Task-scoped | Broad |
|---|---:|---:|
| Targeted edit | 1/10 (10.0%) | 0/10 (0.0%) |
| Test work | 1/10 (10.0%) | 0/10 (0.0%) |
| Diagnose/fix | 2/10 (20.0%) | 4/10 (40.0%) |
| Multi-file feature | 0/10 (0.0%) | 0/10 (0.0%) |

## Failure classes

Across 80 trials:

- 44 coding or test failures
- 17 timeout/request-cap partial outcomes
- 9 prohibited or unrelated change outcomes
- 2 no-workspace-edit outcomes
- 8 full successes

There were 63 complete sessions and 17 capped sessions. The runner classified no provider authentication, proxy, or repeated rate-limit outcome as infrastructure failure; 17 sessions reached the request/time cap. No run row was silently removed.

Evaluator pass count was 11/80. Arm evaluator-pass counts were 7/40 task-scoped and 4/40 broad. Agent test execution was not run in 54 trials. It ran and passed in 7 trials and ran and failed in 19 trials.

## Tool outcomes

The task-scoped allowlists were sufficient at the tool-manifest level for their frozen tasks. No frozen task genuinely required `ls`: none appeared in the task-scoped protocol. The broad arm exposed `ls` in every trial, but no evidence here proves that extra names caused an outcome.

The broad arm had 3 full successes on T05 and 1 on another matched family, while task-scoped had 1 T05 success and successes in T01/T03/T06. Overall matched performance tied. Broad exposure did not produce a measured overall success-rate gain.

Scoring detected unrelated or prohibited changes in 9 trials. Several T08 trials created extra files or virtual environments; T08 had zero full successes in both arms. Repeated T08 diffs can overwhelm changed-file counts and do not represent ordinary source edits.

## Answers

1. Task-scoped full success: 4/40 overall and 1/5, 0/5, 1/5, 0/5, 1/5, 1/5, 0/5, 0/5 for T01–T08.
2. Broad full success was 4/40 overall and 0/5, 0/5, 0/5, 0/5, 4/5, 0/5, 0/5, 0/5. Matched difference was 0 percentage points.
3. Failures were mainly coding/test correctness and request/time caps. Nine rows had unrelated changes. No infrastructure exclusion was used.
4. `ls` was omitted in task-scoped allowlists and no task required directory discovery.
5. Broad exposure did not increase full-success rate overall. Its unrelated-change rows were 3 versus 6 for task-scoped, but T08 environment-generation artifacts make changed-file metrics unreliable for that task.

## Limitations

- Eight synthetic Python tasks are too small to estimate general coding reliability.
- Five repeats per task per arm are low power and give wide intervals.
- The evaluator implementation and fixture quality affect all conclusions.
- Cost and usage were not available as measured values.
- Raw OCI capture hook source and prior capture marker were validated, but the live session hook could not be proven to append one request/response record per scored trial; Pi JSONL and stderr remain the primary run evidence.
- Tool exposure is not a security sandbox. Disposable workspaces and no real external services were used.
- Evaluator-only files were outside each workspace, but a model could inspect outside its workspace with `bash`; evaluator isolation is an operational boundary, not a security claim.
- Port 4000 remained held by the pre-existing LiteLLM process for the full run.

Reproducible ledger and analysis: `ledger.csv`, `analysis.json`, `analysis.csv`, `schedule.csv`, and `scripts/analysis.py`.
