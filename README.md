# Pi Harness Experiments with Llama 3.3 70B

[![Verify Benchmarks and Hygiene](https://github.com/azterizm/improve-pi-harness/actions/workflows/verify.yml/badge.svg)](https://github.com/azterizm/improve-pi-harness/actions/workflows/verify.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Empirical experiments, raw/normalized traces, frozen coding benchmarks, and claim audits examining how **Meta Llama 3.3 70B Instruct** (`oci/meta.llama-3.3-70b-instruct` via LiteLLM + OCI Generative AI) behaves across the **Pi** (`1.7.0`) and **Claude Code** (`2.1.332`) agent harnesses.

Every experiment directory retains its protocol, runner scripts, raw/redacted logs, ledgers, and bounded findings. See [`CLAIM_AUDIT.md`](CLAIM_AUDIT.md) for claim-by-claim verdicts and [`REPRODUCTION.md`](REPRODUCTION.md) for step-by-step third-party reproduction instructions.

## Key Findings (Bounded to Tested Setups)

- **Greeting refusals track tool-schema presence and prompt guidance, not "too much info":**
  - With tools disabled, Pi coding default greeted `10/10` (`hi`). With read-only tools (`read,grep,find,ls`) or a single `read` tool, it produced `8/10` function-limitation refusals and `2/10` other non-greetings (`CLAIM_AUDIT.md` claims 1–2).
  - Adding strict tool-use guidance resolved `hi` refusals in a 3-run pilot (`3/3`), whereas "prioritize latest user message" alone did not (`0/3`).
- **Prompt guardrails do not reliably block irrelevant tool calls:**
  - When exposed to side-effect-free no-op Cron mocks (`CronCreate`, `CronList`, `DeferredToolPlaceholder`), both Pi (`10/10`) and Claude Code (`10/10`) called `CronList` for `"what can u do"`. Even strict tool-use guidance and the refined novelist prompt still called mock Cron tools on `"what can u do"` (`3/3` in the guardrail pilot).
  - When exposed only to a typed `CronCreate` mock and asked to schedule a daily `09:00 UTC` job, Llama called `CronCreate` with exact arguments in `5/5` sessions without complaining about missing tools.
- **Simulated HITL denial (`No`) is not reliably treated as "stop and continue":**
  - Under Pi's `tool_call` block hook (`deny-gate.ts`), `3/3` `CronCreate` sessions retried after the first denial until terminated by the retry cap. Under MCP `isError: true` denial, `1/3` `CronCreate` sessions looped 95 times and timed out (`10` HTTP `429` responses).
- **Task-scoped coding tools vs. broad / Pi default tools (8 synthetic Python tasks, 80 sessions each):**
  - **Task-scoped vs. broad allowlist (`read,grep,find,ls,edit,write,bash`):** tied at `4/40` (`10.0%`) vs. `4/40` (`10.0%`); matched-pair difference `0` percentage points.
  - **Task-scoped vs. Pi default (omitting `--tools`):** `4/40` (`10.0%`) vs. `1/40` (`2.5%`); matched-pair difference `+7.5` percentage points (`4` task-scoped-only, `1` Pi-default-only, `0` both, `35` neither; Wilson 95% intervals overlap: `3.96%–23.05%` vs. `0.44%–12.88%`).

## Experiments Index

| Date | Experiment | Sample / Scope | Primary Report & Evidence |
|---|---|---|---|
| 2026-11-30 | Initial Pi greeting, novelist prompt & multiplication-table check | Single greeting checks + 15 coding runs (`run-*`, `run-mul-table-matrix/`) | [`experiment-report.md`](experiment-report.md) |
| 2026-11-30 | Claude Code initial capability & safe `CronList` check | 2 runs (`run-claude-code/`) | [`experiment-report.md#claude-code-follow-up-2026-11-30`](experiment-report.md#claude-code-follow-up-2026-11-30) |
| 2026-11-30 | Initial claim matrix: Pi greeting (80), Cron mocks, 3-task coding (36), memory pilot | Historical runs prior to raw HTTPX capture | [`CLAIM_AUDIT.md`](CLAIM_AUDIT.md), [`claim-runs/2026-11-30/claim-run-ledger.csv`](claim-runs/2026-11-30/claim-run-ledger.csv) |
| 2026-12-01 | Raw-trace claim check (Pi + Claude Code + HTTPX wire capture) | 110 Pi + 20 Claude Code runs, 150 OCI HTTP 200 exchanges | [`claim-runs/2026-12-01/README.md`](claim-runs/2026-12-01/README.md), [`claim-runs/2026-12-01/small-raw-trace-ledger.csv`](claim-runs/2026-12-01/small-raw-trace-ledger.csv) |
| 2026-12-01 | Tool-visibility & prompt-guardrail pilot | 66 Pi sessions, 114 OCI exchanges (read-only + Cron mocks) | [`claim-runs/2026-12-01/guardrail-pilot/report.md`](claim-runs/2026-12-01/guardrail-pilot/report.md) |
| 2026-12-01 | Relevant `CronCreate` probe & simulated HITL denial | 5 `CronCreate` runs + 6 native-block + 6 MCP-error denial runs | [`claim-runs/2026-12-01/relevant-cron-pilot/report.md`](claim-runs/2026-12-01/relevant-cron-pilot/report.md) |
| 2026-12-01 | Task-scoped vs. broad coding reliability benchmark | 80 Pi sessions (8 frozen Python tasks × 5 repeats × 2 arms) | [`claim-runs/2026-12-01/task-scoped-coding/report.md`](claim-runs/2026-12-01/task-scoped-coding/report.md) |
| 2026-12-02 | Task-scoped vs. Pi default tools rerun | 80 Pi sessions (8 frozen Python tasks × 5 repeats × 2 arms) | [`claim-runs/2026-12-01/task-scoped-vs-default-tools/report.md`](claim-runs/2026-12-01/task-scoped-vs-default-tools/report.md) |

## Repository Layout

- [`CLAIM_AUDIT.md`](CLAIM_AUDIT.md) — Claim-by-claim verdict table (`Confirmed`, `Supported`, `False`, `Overbroad`, `Mixed`) with trace citations.
- [`REPRODUCTION.md`](REPRODUCTION.md) — Third-party reproduction guide (offline verification, behavioral runs, and 80-session coding benchmarks).
- [`experiment-report.md`](experiment-report.md) — Initial 2026-11-30 Pi & Claude Code observations.
- [`plan.md`](plan.md), [`MECHANISM_INVESTIGATION_PLAN.md`](MECHANISM_INVESTIGATION_PLAN.md), [`RAW_TRACE_CLAIM_CHECK_PLAN.md`](RAW_TRACE_CLAIM_CHECK_PLAN.md), [`TASK_SCOPED_CODING_RELIABILITY_PLAN.md`](TASK_SCOPED_CODING_RELIABILITY_PLAN.md) — Investigation and execution plans.
- [`GATES.md`](GATES.md) — Execution gate log for the `task-scoped-coding` benchmark.
- `run-*/`, `run-mul-table-matrix/`, `run-claude-code/` — Earliest raw harness logs from 2026-11-30.
- `claim-runs/2026-11-30/` — Initial claim-audit matrices, no-op mock MCP server (`mock-cron-mcp.py`), memory-injection extensions (`memory-hidden.ts`, `memory-visible.ts`), and 3-task coding runs.
- `claim-runs/2026-12-01/` — Raw HTTPX capture hook (`trace_capture/sitecustomize.py`), claim-check runners (`run-pi-checks.py`, `run-claude-checks.py`), guardrail pilot, relevant-cron / HITL denial probes, and both 80-session coding benchmarks (`task-scoped-coding/`, `task-scoped-vs-default-tools/`).

## Quick Start (Offline Verification)

Verify frozen benchmark integrity, evaluator controls (`known_good.patch` passes, `known_bad.patch` fails), gate checks, and statistical aggregation without any API key or LLM endpoint:

```sh
for g in g1 g2 g3 g4 g5 g6 g7; do
  python3 claim-runs/2026-12-01/task-scoped-coding/scripts/verify-gates.py "$g"
  python3 claim-runs/2026-12-01/task-scoped-vs-default-tools/scripts/verify-gates.py "$g"
done

python3 claim-runs/2026-12-01/task-scoped-coding/scripts/analysis.py
python3 claim-runs/2026-12-01/task-scoped-vs-default-tools/scripts/analysis.py
```

For live model runs (Pi, Claude Code, raw HTTPX capture, and coding benchmarks), follow [`REPRODUCTION.md`](REPRODUCTION.md).

## Safety, Redaction, and Limitations

- **No secrets or real side effects:** No API keys, proxy keys, `auth.json` credentials, or real cron/scheduler mutations exist in this repository. Retained traces have OCI OCIDs (`<REDACTED_OCID>`) and local user paths (`<HOME>`, `<REPO_ROOT>`, `<REDACTED_PATH>`) redacted.
- **No-op mocks only:** All `CronCreate`, `CronList`, and `DeferredToolPlaceholder` runs used local stdio MCP no-op servers that record calls without touching any real scheduler.
- **Tool allowlists are not a sandbox:** In coding benchmarks, `bash` can act outside workspace boundaries; all trials ran in disposable `TemporaryDirectory` copies with Python stdlib-only tasks.
- **Bounded scope:** Results describe the tested OCI Llama 3.3 70B Instruct endpoint, Pi `1.7.0`, Claude Code `2.1.332`, and the specific synthetic prompts/tasks; they do not generalize to all models or software engineering workloads.

## License

Released under the [MIT License](LICENSE).
