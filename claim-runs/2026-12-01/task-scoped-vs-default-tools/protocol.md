# Task-scoped versus Pi default tools protocol

sample_phase: main

## Scope

Compare the frozen eight-task coding benchmark with task-scoped built-in tools versus Pi's default tool exposure. This rerun is separate from the earlier task-scoped-versus-broad experiment.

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
- Default system prompt: unchanged in both arms
- Extensions: disabled with `--no-extensions`
- MCP: disabled with `--no-mcp`
- Skills: disabled with `--no-skills`
- Prompt templates: disabled with `--no-prompt-templates`
- AGENTS/CLAUDE context files: disabled with `--no-context-files`
- Sessions: disabled with `--no-session`
- Output mode: JSON with `--print`
- Wall-time limit: 120 seconds per session
- Request-turn cap: 10
- Fixed seed: `20261202`
- Existing port `4000` listener: preserved and never replaced

## Conditions

A. `task_scoped`: explicit family tool manifests:

- Targeted edit: `read,edit,bash`
- Test work: `read,edit,bash`
- Diagnose/fix: `read,grep,find,edit,bash`
- Multi-file feature: `read,grep,find,edit,write,bash`

B. `pi_default`: no `--tools`/`--no-tools` argument; the profile supplies default tools. Pi reads defaultTools from `<HOME>/.pi/agent-test/settings.json`: `read,grep,find,ls,edit,write,bash`.

No MCP or extension tools are enabled. The default arm is not an uncontrolled real-surface run: it uses the same profile and only uses the profile's listed built-in coding tools.

## Pilot and main sample

Run 32 sessions first: two repeats per task and arm. Randomize arm order within each matched task/repeat pair and shuffle the full order from fixed seed `20261202`. Retain pilot rows if no protocol change follows.

Stop after pilot if provider instability or cost makes 80-run target impractical. Otherwise run repeats 3–5 to 80 sessions: 8 tasks × 5 repeats × 2 arms.

## Isolation and safety

Each trial uses a fresh disposable Python TemporaryDirectory workspace copied from the exact frozen starting snapshot. Work occurs outside the research repository. No credentials, private data, production files, or real external services are included. The trial is disposable.

The allowlist is not a security sandbox. Bash can act beyond its name. No real external side effects are allowed by task fixtures.

## Scoring

Primary full success requires evaluator pass, requested code/test change, no unrelated/prohibited paths, and preserved interface invariants.

Retain workspace diff, evaluator output, visible tests, Pi JSONL, stderr, tool calls, sessions, duration, usage/cost if returned, status, and exclusion reason.

## Capture

Preserve Pi JSONL and stderr for every trial. Retain raw OCI capture when the existing capture hook works. Do not claim hidden isolation; evaluators remain outside model workspaces only as an operational separation.
