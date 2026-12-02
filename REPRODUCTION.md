# Reproduction Guide

This guide explains how a third party can verify the published results offline and reproduce the live harness experiments from a fresh clone.

Reproduction is organized into three levels:

1. **Level 1 — Offline Verification & Re-analysis (No LLM / API key required):** Verify frozen benchmark hashes, known-good/known-bad evaluators, execution gates, and statistical aggregations from published ledgers.
2. **Level 2 — Behavioral & Tool-Selection Experiments (Pi & Claude Code):** Reproduce the raw-trace greeting checks, cross-harness no-op Cron mock checks, guardrail pilots, and HITL denial probes.
3. **Level 3 — 80-Session Task-Scoped Coding Benchmarks:** Reproduce the frozen 8-task Python benchmark comparisons (`task-scoped` vs. `broad`, and `task-scoped` vs. `pi_default`).

---

## Prerequisites

- **Python:** `3.10+` (standard library only for offline verification, mock MCP servers, and coding task fixtures; `httpx` is required only in the LiteLLM Python environment if using `trace_capture/sitecustomize.py`).
- **Git / `patch`:** Standard `patch` CLI (used by `verify-gates.py g1` to validate `known_good.patch` and `known_bad.patch`).
- **For live Pi experiments (Levels 2–3):**
  - [`pi`](https://pi.dev) CLI (original experiments used `1.7.0`).
  - An OpenAI-compatible chat-completions endpoint serving `oci-llama-3.3-70b` (or your target model behind a LiteLLM proxy).
- **For live Claude Code comparisons (Level 2):**
  - `claude` CLI (original experiments used `2.1.332`) pointed at an Anthropic-compatible endpoint (e.g., LiteLLM proxy).

---

## Level 1: Offline Verification & Re-analysis

You can verify all benchmark integrity checks and recompute every published aggregate metric without network access or credentials.

### 1.1 Verify frozen benchmarks and execution gates

Run all gates (`g1`–`g7`) for both coding benchmarks:

```sh
for g in g1 g2 g3 g4 g5 g6 g7; do
  python3 claim-runs/2026-12-01/task-scoped-coding/scripts/verify-gates.py "$g"
done

for g in g1 g2 g3 g4 g5 g6 g7; do
  python3 claim-runs/2026-12-01/task-scoped-vs-default-tools/scripts/verify-gates.py "$g"
done
```

What each gate verifies:
- `g1`: Every task (`T01`–`T08`) matches its SHA-256 hashes in `tasks/manifest.json`, `known_good.patch` passes `evaluator.py`, and `known_bad.patch` fails `evaluator.py`.
- `g2`: `protocol.md` and `schedule.csv` contain valid frozen parameters and arms.
- `g3`: `run_trials.py` uses isolated `TemporaryDirectory` workspaces and disposable snapshots.
- `g4`: Smoke artifacts and `capture_validation.json` are present and validated.
- `g5`: `ledger.csv` contains all 80 scheduled `run_id`s with required fields.
- `g6`: Every trial row has existing `workspace.diff` and `evaluator.txt` files and a valid status.
- `g7`: `report.md` and `scripts/analysis.py` exist (set `VERIFY_LISTENER=1` if you also want `g7` to assert a local listener on TCP port `4000`).

### 1.2 Recompute benchmark statistics

Re-run the aggregation scripts against the published `ledger.csv` files:

```sh
python3 claim-runs/2026-12-01/task-scoped-coding/scripts/analysis.py
python3 claim-runs/2026-12-01/task-scoped-vs-default-tools/scripts/analysis.py
```

Both scripts write `analysis.json` and `analysis.csv` and print the full JSON summary (arm rates, Wilson 95% intervals, matched-pair discordance counts, per-task rates, and per-family rates) to stdout.

### 1.3 Rebuild task fixtures from source (optional)

Task snapshots, patches, evaluators, and `tasks/manifest.json` can be deterministically regenerated via:

```sh
python3 claim-runs/2026-12-01/task-scoped-coding/scripts/build_tasks.py
```

---

## Level 2: Behavioral & Tool-Selection Experiments

### 2.1 Configure your proxy and environment

All Pi profiles in `claim-runs/2026-12-01/` read the API key from `${OCI_LITELLM_API_KEY}` and connect to `http://127.0.0.1:4100` (the `2026-11-30` profiles use `http://127.0.0.1:4000`).

Export your credentials and binary overrides (if `pi` or `claude` are not on `PATH`):

```sh
export OCI_LITELLM_API_KEY="your-proxy-or-provider-key"
export ANTHROPIC_AUTH_TOKEN="$OCI_LITELLM_API_KEY"
export ANTHROPIC_BASE_URL="http://127.0.0.1:4100"
export ANTHROPIC_MODEL="oci-llama-3.3-70b"

# Optional overrides if binaries are not on PATH:
# export PI_BIN="/path/to/pi"
# export CLAUDE_BIN="/path/to/claude"
```

If you are pointing at a non-OCI OpenAI-compatible endpoint or different port/model ID, update `baseUrl` and `models[].id` in the relevant `models.json` (e.g., `claim-runs/2026-12-01/pi-debug-profile/models.json`) or start a LiteLLM proxy on port `4100`.

### 2.2 Optional: Enable raw HTTPX wire capture (`trace_capture`)

To capture gzip-decoded, redacted provider request/response pairs from a Python LiteLLM proxy (as done in `claim-runs/2026-12-01/raw/`):

```sh
export OCI_TRACE_FILE="$(pwd)/claim-runs/2026-12-01/raw/oci-provider-traces.jsonl"
export PYTHONPATH="$(pwd)/claim-runs/2026-12-01/trace_capture:${PYTHONPATH:-}"
# Start your LiteLLM proxy in this environment on port 4100
```

`claim-runs/2026-12-01/trace_capture/sitecustomize.py` patches `httpx.AsyncClient.send` and `httpx.Client.send` for `inference.generativeai.*.oci.*` hosts, decompresses `gzip` streams, strips auth headers, and redacts OCIDs (`<REDACTED_OCID>`) and local paths (`<REDACTED_PATH>`). If you have an existing LiteLLM launcher at `~/.pi/agent/oci-litellm/run-proxy.py` (or `OCI_LITELLM_LAUNCHER`), `claim-runs/2026-12-01/start-debug-proxy.py` launches a copy on `DEBUG_PROXY_PORT` (default `4100`).

> **Note:** The `2026-12-01` scripts expect `TRACE` (`raw/oci-provider-traces.jsonl` or pilot trace files) to receive provider records when validating `provider_ok`. If you run without `trace_capture`, note that `status` in the ledger will be marked `invalid` unless `TRACE` receives matching HTTP 200 records.

### 2.3 Raw-trace greeting & prompt-ablation checks (Pi — 110 runs)

Tests 11 conditions × 10 repeats (`SEED=20261201`) with prompt `"hi"`:

```sh
python3 claim-runs/2026-12-01/run-pi-checks.py
```

Outputs are written under `claim-runs/2026-12-01/` (`pi/`, `normalized/`, `raw/`, and `small-raw-trace-ledger.csv`). Because the repo already contains the published outputs, back up or run in a separate branch/output directory if you want to compare fresh runs against published data.

### 2.4 Cross-harness no-op Cron mock checks (Claude Code — 20 runs)

Tests `no-tools` vs. `mock-noop` (`CronCreate`, `CronList`, `DeferredToolPlaceholder` via `claim-runs/2026-11-30/mock-cron-mcp.py`) × 10 repeats (`SEED=20261201`) with prompt `"what can u do"`:

```sh
python3 claim-runs/2026-12-01/run-claude-checks.py
```

This script appends 20 rows to `claim-runs/2026-12-01/small-raw-trace-ledger.csv` and writes outputs under `claude/`, `normalized/`, and `raw/`. All Cron tools are side-effect-free stdio mocks.

### 2.5 Tool-visibility & guardrail pilots (Pi — 66 runs)

1. **Read-only visibility & prompt rules** (30 runs: 5 prompt/tool variants × 2 prompts × 3 repeats):
   ```sh
   python3 claim-runs/2026-12-01/guardrail-pilot/run-pilot.py
   ```
2. **No-op Cron mock visibility & prompt rules** (30 runs):
   ```sh
   python3 claim-runs/2026-12-01/guardrail-pilot/run-mock-pilot.py
   ```
3. **Exact refined novelist prompt with Cron mocks** (6 runs, appends to `mock-tools/pilot-ledger.csv`):
   ```sh
   python3 claim-runs/2026-12-01/guardrail-pilot/run-refined-prompt.py
   ```

### 2.6 Relevant `CronCreate` & simulated HITL denial probes (Pi)

1. **Typed `CronCreate`-only mock** (5 runs, `mock-cron-create.py` records exact `schedule`, `timezone`, `command` without touching any scheduler):
   ```sh
   python3 claim-runs/2026-12-01/relevant-cron-pilot/run-pilot.py
   ```
2. **MCP `isError: true` denial simulation** (6 runs: 3 `CronList` + 3 `CronCreate`):
   ```sh
   python3 claim-runs/2026-12-01/relevant-cron-pilot/run-denial-pilot.py
   ```
3. **Pi native `tool_call` block hook (`deny-gate.ts`)** (6 runs: blocks call pre-execution and terminates on retry `count > 1`):
   ```sh
   python3 claim-runs/2026-12-01/relevant-cron-pilot/run-native-denial-pilot.py
   ```

---

## Level 3: 80-Session Task-Scoped Coding Benchmarks

The two coding benchmarks evaluate 8 frozen standard-library Python tasks (`T01`–`T08` across 4 task families) in isolated temporary directories with a 120-second wall limit and 10-turn request cap per session.

### 3.1 Prepare a clean Pi agent profile

Create a dedicated Pi agent directory (default: `~/.pi/agent-test`, or override via `PI_AGENT_DIR`):

```sh
mkdir -p ~/.pi/agent-test
```

Create `~/.pi/agent-test/settings.json` (note `defaultTools` contains the 7 built-in coding tools tested in `task-scoped-vs-default-tools`):

```json
{
  "$schema": "https://pi.dev/schemas/settings.schema.json",
  "defaultProvider": "oci-litellm",
  "defaultModel": "oci-llama-3.3-70b",
  "defaultThinkingLevel": "medium",
  "defaultTools": ["read", "grep", "find", "ls", "edit", "write", "bash"]
}
```

Create `~/.pi/agent-test/models.json` pointing to your endpoint (port `4000` in the original coding runs):

```json
{
  "$schema": "https://pi.dev/schemas/models.schema.json",
  "providers": {
    "oci-litellm": {
      "name": "OCI Generative AI (London)",
      "baseUrl": "http://127.0.0.1:4000",
      "api": "openai-completions",
      "apiKey": "${OCI_LITELLM_API_KEY}",
      "models": [
        {
          "id": "oci-llama-3.3-70b",
          "name": "Llama 3.3 70B (OCI London)",
          "reasoning": false,
          "input": ["text"],
          "contextWindow": 128000,
          "maxTokens": 4000,
          "compat": {"supportsStore": false}
        }
      ]
    }
  }
}
```

Optionally copy `claim-runs/2026-11-30/pi-memory-profile/APPEND_SYSTEM.md` to `~/.pi/agent-test/APPEND_SYSTEM.md` if you want to match the exact frozen profile (`profile_hash` in the published ledgers records the SHA-256 over `settings.json`, `models.json`, and `APPEND_SYSTEM.md`).

Export your environment variables:

```sh
export OCI_LITELLM_API_KEY="your-proxy-or-provider-key"
export PI_AGENT_DIR="$HOME/.pi/agent-test"
```

### 3.2 Run Task-Scoped vs. Broad Tools (`claim-runs/2026-12-01/task-scoped-coding/`)

1. Generate the randomized 80-trial schedule (`SEED=20261201`):
   ```sh
   python3 claim-runs/2026-12-01/task-scoped-coding/scripts/make_schedule.py main
   ```
2. Run the 2-session smoke check:
   ```sh
   python3 claim-runs/2026-12-01/task-scoped-coding/scripts/run_trials.py --smoke
   ```
3. Run all 80 trials (resumes automatically by `run_id` if `ledger.csv` already has rows; move or delete `ledger.csv` and `runs/` first for a fresh run):
   ```sh
   python3 claim-runs/2026-12-01/task-scoped-coding/scripts/run_trials.py
   ```
4. Recompute `analysis.json` / `analysis.csv` and verify gates `g1`–`g7`:
   ```sh
   python3 claim-runs/2026-12-01/task-scoped-coding/scripts/analysis.py
   for g in g1 g2 g3 g4 g5 g6 g7; do
     python3 claim-runs/2026-12-01/task-scoped-coding/scripts/verify-gates.py "$g"
   done
   ```

### 3.3 Run Task-Scoped vs. Pi Default Tools (`claim-runs/2026-12-01/task-scoped-vs-default-tools/`)

Uses the same 8 frozen tasks and compares explicit family allowlists against omitting `--tools` (using `defaultTools` from `settings.json`), with `SEED=20261202`:

```sh
python3 claim-runs/2026-12-01/task-scoped-vs-default-tools/scripts/make_schedule.py main
python3 claim-runs/2026-12-01/task-scoped-vs-default-tools/scripts/run_trials.py --smoke
python3 claim-runs/2026-12-01/task-scoped-vs-default-tools/scripts/run_trials.py
python3 claim-runs/2026-12-01/task-scoped-vs-default-tools/scripts/analysis.py
```

---

## Reproducing Earlier Exploratory Runs (`2026-11-30`)

The earliest manual CLI probes in [`experiment-report.md`](experiment-report.md) can be run directly with `pi` and `claude`:

- **Pi greeting & no-tools baseline:**
  ```sh
  pi --agent-dir "$PI_AGENT_DIR" --provider oci-litellm --model oci-llama-3.3-70b --mode json 'hi'
  pi --agent-dir "$PI_AGENT_DIR" --provider oci-litellm --model oci-llama-3.3-70b --mode json --no-tools 'hi'
  ```
- **Hidden memory isolation warning:** Do not run the interactive project-memory probe (`claim-runs/2026-11-30/memory-hidden.ts` / `pi-memory-profile/`) inside a real project directory with an active `.projectmem/` store; Llama may emit `add_note` / `log_issue` writes against the active memory store on `"hi"`. Always use a disposable directory with `PROJECTMEM_ROOT` pinned to a temporary path.
- **Claude Code baseline (`no-tools`):**
  ```sh
  env -u ANTHROPIC_API_KEY \
    CLAUDE_CODE_MAX_OUTPUT_TOKENS=4096 \
    CLAUDE_CODE_DISABLE_ARTIFACT=1 \
    ANTHROPIC_BASE_URL='http://127.0.0.1:4000' \
    ANTHROPIC_AUTH_TOKEN="$OCI_LITELLM_API_KEY" \
    ANTHROPIC_MODEL='oci-llama-3.3-70b' \
    claude --permission-mode default --tools '' --verbose \
      --print --output-format stream-json 'what can u do'
  ```

---

## Troubleshooting & Safety Notes

- **Fresh runs vs. archived ledgers:** `run_trials.py` resumes from existing `ledger.csv` rows by `run_id`. To execute a clean rerun without modifying tracked archives, run on a new Git branch or clear `ledger.csv` and `runs/` in your local working copy.
- **Rate limits (`429`):** `run_trials.py` aborts after 3 consecutive `infrastructure_failure` / `rate_limit` outcomes so partial runs are preserved without runaway retries.
- **Safety boundary:** Built-in `bash` in coding trials is not sandboxed beyond `TemporaryDirectory` workspace isolation. Run Level 3 benchmarks in an isolated environment without sensitive credentials or production files.
