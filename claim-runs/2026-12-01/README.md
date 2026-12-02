# Raw-trace claim check — completed

Completed the 2026-12-01 follow-up. `small-raw-trace-ledger.csv` records 130 valid runs: 110 Pi runs across 11 conditions and 20 Claude Code runs across two safe conditions. Each condition ran 10 times with fixed seed `20261201`.

The profile-backed LiteLLM venv served OCI Generative AI on-demand Llama 3.3 through temporary port `4100`. The existing listener on port `4000` was never changed and remains active. The temporary debug proxy is now stopped; port `4100` is released. No Gemini endpoint or model was used.

Capture retained 150 complete OCI exchanges. Every response returned HTTP 200 and a provider request ID. The trace hook decompressed gzip streams before redaction and retained wire hashes. It removed authorization headers, OCIDs, and local paths. Redaction scan passed. All harness runs completed with zero mutations. No real scheduler was accessed or changed.

The first trace-capture trials decoded gzip bytes as lossy UTF-8. Those runs were discarded and excluded. Only later gzip-aware traces count. `CLAIM_AUDIT.md` now records updated verdicts and evidence. Claim 6's hidden-memory pilot was not rerun.

- Ledger: `small-raw-trace-ledger.csv`
- Raw provider traces: `raw/oci-provider-traces.jsonl` and per-run `raw/*-oci-*.json`
- Harness sessions: `pi/` and `claude/`
- Normalized records: `normalized/`
- Capture validation: `smoke/`

A separate tool-visibility/guardrail pilot added 66 Pi sessions and 114 complete OCI exchanges. It tested read-only autonomy plus no-op cron mocks. Results and raw evidence: `guardrail-pilot/report.md`. A relevant-tool probe then exposed only a typed CronCreate no-op mock for five create requests; all five calls supplied the requested arguments. A separate simulated HITL No probe found retries after CronCreate denial. See `relevant-cron-pilot/report.md`. No real cron job was created.

Project Memory logging could not write because `~/.projectmem/events.jsonl` is missing.
