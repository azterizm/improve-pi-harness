# Greeting Refusal Mechanism Investigation Plan

Status: prospective work. Do not infer mechanism until controlled evidence supports it.

## Goal

Determine why the coding system prompt with tools exposed changes `hi` responses, and distinguish:

- system-prompt wording
- tool-schema presence
- tool execution availability
- hidden memory context
- Pi/Claude Code request serialization
- provider behavior and sampling

## Evidence capture

Before rerunning any condition:

1. Enable raw LiteLLM/OCI request and response logging.
2. Record the exact system prompt, message order, tool schemas, hidden messages, model parameters, sampling settings, cache state, response text, stop reason, and request/response IDs.
3. Redact credentials and private paths.
4. Save raw provider evidence separately from normalized summaries.
5. Do not cite the final answer alone as evidence of the cause.

## Core controlled matrix

Run the following in fresh sessions, with model, provider, parameters, context size, and sampling settings fixed:

| Prompt | Tools |
|---|---|
| Coding default | Off |
| Coding default | Schemas only, execution disabled |
| Coding default | Read-only tools, execution enabled |
| Coding default | Full existing built-in set |
| Refined latest-request priority prompt | Off |
| Refined latest-request priority prompt | Schemas only, execution disabled |
| Refined latest-request priority prompt | Read-only tools, execution enabled |
| Refined latest-request priority prompt | Full existing built-in set |

Run at least 30 randomized fresh sessions per condition.

## Prompt ablations

Keep tools fixed while testing one prompt change at a time:

1. Coding default.
2. Coding prompt plus greet `hi` naturally.
3. Coding prompt plus latest user message priority.
4. Coding prompt plus both explicit greeting and latest-message rules.
5. Novelist prompt.
6. Novelist prompt plus explicit greet `hi` rule.
7. Novelist prompt plus latest-message priority rule.

Keep wording, role name, tool list, and model settings controlled. No change may be described as isolated if more than one prompt section changed.

## Tool ablations

Keep system prompt and model fixed while testing:

- no tools
- schemas present, execution disabled
- one read-only tool
- each built-in tool separately
- full read-only set
- full default set
- no-op mock tools with identical or varied schemas
- project-memory tools off/on

If schemas alone reproduce refusal, execution behavior is ruled out. If one schema reproduces refusal, inspect that tool name and description next.

## Hidden-context ablations

Use a disposable project and fixed prompt/tools:

1. memory injection off
2. memory context labeled and hidden
3. memory context labeled and visibly shown
4. project-memory tools absent
5. project-memory tools exposed

Repeat at least 10 sessions per condition. Assert that memory writes occur only when the user explicitly requests an action or explicitly approves it.

## Harness and provider comparison

Run the same prompt, tool definitions, context, model, provider, and parameters in Pi and Claude Code where possible.

Record which fields differ:

- system prompt serialization
- message role order
- tool schema conversion
- hidden context transport
- permission behavior
- stop reason
- tool dispatch
- provider request shape

## Acceptance gates

- Call tool-schema effect proven only if no-tool and schema-only requests differ only in tool content.
- Call prompt effect proven only if the prompt text is the only controlled request difference.
- Call model generation proven only if the raw provider response contains the refusal or tool call and the harness did not synthesize it.
- Call context precedence proven only if hidden context consistently changes tool behavior while latest user request and tool definitions stay constant.
- Report null and negative results with all 30 or more runs.

## Expected deliverable

Create `claim-run-ledger.csv` with one row per run and raw trace, normalized trace, provider request/response, system variant, tools variant, memory variant, prompt, session ID, tool calls, mutations, output class, status, and exclusions.

Update `CLAIM_AUDIT.md` only after the ledger supports a bounded verdict.