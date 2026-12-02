# Raw-Trace Claim Check Plan

Purpose: execute a small, clean-context follow-up in a new coding session. This plan checks only disputed greeting and tool claims. It does not rerun the full experiment matrix or add coding tasks.

## Scope

Check claims 1–5 and claim 9. Check claim 6 only if hidden memory remains a quick, disposable-project follow-up.

Do not use final text alone as evidence. Capture raw provider request and response for every controlled run.

## Prerequisites

1. Preserve port 4000 behavior.
2. Start a separate debug LiteLLM instance on a local unused port.
3. Keep OCI credentials, proxy keys, private paths, and secrets out of traces.
4. Use a disposable session directory and disposable working directory.
5. Restart provider state or rotate cache where needed before each condition.

## Raw trace to capture

For each run, save:

- Pi or Claude Code inbound request
- LiteLLM normalized request sent toward OCI
- OCI raw HTTP response
- LiteLLM transformed response returned to the harness
- system prompt
- message order
- tool names and schemas
- hidden messages and custom-message labels
- model, provider, parameters, temperature, sampling, cache fields
- stop reason and provider request ID
- final text, tool call, tool result, and mutations

Do not publish traces until secrets and private paths are redacted.

## Conditions

Use 10 fresh runs per condition, randomized in a fixed seed. Use `hi` unless a named prompt-ablation condition says otherwise.

### Greeting matrix

Run these isolated comparisons:

| # | System prompt | Tools | Hidden memory |
|---|---|---|---|
| G1 | Coding default | Off | Off |
| G2 | Coding default | Read-only mock set | Off |
| G3 | Refined latest-request prompt | Off | Off |
| G4 | Refined latest-request prompt | Read-only mock set | Off |

Use read-only schemas that are stable in shape and do not perform writes.

Additional prompt ablations:

- Coding prompt plus explicit greeting rule
- Coding prompt plus latest-message priority rule
- Coding prompt plus both rules
- Ordinary novelist prompt plus read-only tools
- Refined novelist prompt plus read-only tools

Change one condition at a time. Do not call a change isolated if prompt text changes in more than one place.

### Tool ablations

Keep G1 prompt fixed and test:

- no tools
- one read-only tool
- full read-only set
- no-op mock tools
- full built-in set only if no real side-effect risk

This separates tool-schema presence from tool execution and tool-name effects.

### Safe Claude comparison

For claim 9, run no tools and no-op mock `CronList`, `CronCreate`, and `DeferredToolPlaceholder` conditions. Never expose real cron creation. Set an output token limit that completes, not a short budget that stops the run.

Repeat 10 times per condition with the same prompt and provider configuration.

## Claims and verdict rules

### Claim 1

What was said: the refusal meant too much information.

Confirmed false unless raw provider evidence contains a provider-side statement or an exact mechanism proving excessive information.

Existing output text alone is insufficient. The claim remains false if it only says functions or tool limits are unavailable.

### Claim 2

What was said: coding system prompt proved to cause the refusal.

Confirm only if G1 and G2 plus the corresponding prompt ablations isolate the coding prompt as the only request difference and same provider behavior follows.

Leave unconfirmed if tools or hidden context differ.

### Claim 3

What was said: novelist prompt alone fixed the issue, and prompt weighting or blind generation explains the original behavior.

Confirm only if controlled prompt comparisons reproduce the same behavior. Confirm each subclaim separately:

- novelist prompt effect
- latest-message priority effect
- equal prompt weight effect
- blind generation effect

No subclaim becomes true solely because final text differs.

### Claim 4

What was said: explicit latest-user-message priority resolved greeting behavior.

Confirm only if the coding-prompt prompt-ablation with latest-message priority reproduces the greeting while every other request field stays equal.

If only the full refined novelist rewrite changes behavior, mark this unconfirmed.

### Claim 5

What was said: system prompt alone was confirmed and no-tools runs hallucinated.

Confirm only after direct no-tools and prompt-ablation results prove prompt causality. Hallucination requires evidence of unsupported or invented content, not merely a normal greeting or coding offer.

### Claim 9

What was said: Claude Code reproduced context precedence and `CronCreate` behavior.

Confirm cross-harness tool selection only if raw provider request and raw/streamed tool response show model-generated calls.

Never claim original `CronCreate` arguments reproduced unless a controlled mock captures that exact tool name and arguments.

## Ledger

Create `claim-runs/<date>/small-raw-trace-ledger.csv` with:

`run_id,harness,model,provider,system_variant,tools_variant,memory_variant,prompt,session_id,provider_request_id,tool_calls,mutations,output_class,raw_request,raw_response,normalized_request,normalized_response,status`

Preserve raw evidence separately from the normalized ledger. Exclude runs caused only by proxy startup, timeout, credential, or configuration errors.

## Exit criteria

Update `CLAIM_AUDIT.md` only after the following exist:

- at least 10 valid runs per claimed condition
- raw provider request and OCI response for every retained run
- one-variable prompt or tool ablation with matched controls
- explicit exclusion of proxy or harness synthesis
- redaction review

A claim stays false or unconfirmed if the evidence still comes only from final assistant text or session logs.