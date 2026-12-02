# Task-scoped versus Pi default tools report

## Verdict

Task-scoped tool exposure performed better in this matched rerun.

- Task-scoped: 4/40 full successes, 10.0%
- Pi default built-ins: 1/40 full success, 2.5%
- Absolute matched difference: +7.5 percentage points in favor of task-scoped

The rerun used the same frozen benchmark, model, provider, profile, prompts, runtime limits, and evaluator. Only task-tool exposure differed. Pi default omitted `--tools` and used the profile's seven built-in defaults: `read,grep,find,ls,edit,write,bash`. The task-scoped arm used explicit family allowlists.

This is evidence for the tested setup and tasks only. It does not estimate general coding reliability.

## Matched analysis

Matched task/repeat pairs:

- Both succeeded: 0 pairs
- Task-scoped only: 4 pairs
- Pi-default only: 1 pair
- Neither succeeded: 35 pairs
- Discordant-pair difference: +7.5 percentage points

Wilson intervals for arm totals:

- Task-scoped: 4/40, 10.0%, 95% interval 3.96%–23.05%
- Pi default: 1/40, 2.5%, 95% interval 0.44%–12.88%

## Per-task rates

| Task | Task-scoped | Pi default |
|---|---:|---:|
| T01 | 1/5 (20%) | 0/5 (0%) |
| T02 | 0/5 (0%) | 0/5 (0%) |
| T03 | 1/5 (20%) | 0/5 (0%) |
| T04 | 2/5 (40%) | 0/5 (0%) |
| T05 | 0/5 (0%) | 1/5 (20%) |
| T06 | 0/5 (0%) | 0/5 (0%) |
| T07 | 0/5 (0%) | 0/5 (0%) |
| T08 | 0/5 (0%) | 0/5 (0%) |

Task-scoped scored successes on T01, T03, and T04. Pi default scored one success on T05. T05 evaluator passed in multiple task-scoped rows, but prohibited extra changes prevented full success.

## Per-family rates

| Family | Task-scoped | Pi default |
|---|---:|---:|
| Targeted edit | 1/10 (10%) | 0/10 (0%) |
| Test work | 3/10 (30%) | 1/10 (10%) |
| Diagnose/fix | 0/10 (0%) | 1/10 (10%) |
| Multi-file feature | 0/10 (0%) | 0/10 (0%) |

## Failure classes

Across 80 trials:

- 35 coding or test failures
- 20 timeout/request-cap outcomes
- 16 prohibited or unrelated change outcomes
- 4 no-workspace-edit outcomes
- 5 full successes

Evaluator pass count was 13/80. Agent tests ran and passed in 10 trials and ran and failed in 18 trials. Agent tests were not run in 52 trials.

## Interpretation

The default arm exposed the same built-in names as the prior broad arm, plus setting profile behavior. It did not gain a performance benefit here. Task-scoped exposure improved full success under this rerun, mostly because it avoided T05 default failure and succeeded in T01, T03, and T04.

Several default-arm successes were not full successes because extra files or virtual environments changed prohibited paths. T08 again produced no full success in either arm.

Tool exposure is not a security sandbox. `bash` remained available, and task-scoped allowlists differ by family but not by security authority.

## Limitations

- Eight synthetic Python tasks provide low power.
- Five repeats per task give wide uncertainty.
- The 95% arm intervals overlap substantially.
- The matched normal interval was not calculated separately in this report; the raw matched counts are decisive for the observed difference.
- Cost and usage were unavailable; no cost claim is made.
- Port `4000` remained unchanged.
- Raw OCI capture is limited to existing hook validation plus Pi JSONL and stderr evidence.
- The result is tied to OCI Llama 3.3 70B, Pi 1.7.0, the frozen profile, and the 2026-12-02 rerun.

Reproducible artifacts: `ledger.csv`, `schedule.csv`, `analysis.json`, `analysis.csv`, `scripts/analysis.py`, and task snapshots under `tasks/`.
