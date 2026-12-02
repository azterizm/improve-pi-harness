# Llama 3.3 Pi Harness: Evidence-First Project Plan

## Current next experiment

Execute `TASK_SCOPED_CODING_RELIABILITY_PLAN.md` in a fresh session to compare task-scoped versus broad coding tools with OCI Llama 3.3. That file is the focused, self-contained run brief. Keep port `4000`; do not rerun prior greeting, Cron, or no-tools studies.

## Goal

Build and evaluate a lightweight harness that helps Llama 3.3 70B Instruct complete realistic coding tasks in Pi with less repeated prompting and better, more consistent results. Establish from observable evidence whether context management is the main failure source, identify other causes, and compare the same task protocol against Claude Code.

This is a plan, not a finding. Do not describe the context-management hypothesis as proven until the experiments support it.

## Starting assumptions

- Historical assumption when this plan was first written: the folder was empty. This is superseded; prior artifacts now exist. Use `TASK_SCOPED_CODING_RELIABILITY_PLAN.md` for the next experiment.
- Use the dedicated Pi profile at `~/.pi/agent-test` for this project, keeping its configuration and experiment state separate from the default profile.
- The reported Llama failures and quality decline are user observations to investigate, not yet independently verified measurements.
- Access to the relevant Pi sessions/logs, model endpoint, and Claude Code may be needed. Record any unavailable access as a limitation; do not fabricate evidence.
- “Same process” means matched task, repository snapshot, task instructions, acceptance tests, and evaluation rubric. Tooling and model-specific configuration may differ and must be documented.

## Questions to answer

1. What does “doesn't work” mean in concrete, repeatable task outcomes?
2. Do logs show missing, stale, truncated, duplicated, or poorly prioritized context? At which step does useful state get lost?
3. Do context interventions improve outcomes against a no-harness baseline, across repeated tasks and runs?
4. Could failures instead come from model capability, prompt ambiguity, tool use, latency, sampling, Pi configuration, or evaluation noise?
5. On matched tasks, what does Claude Code do differently in context handling, tool orchestration, state persistence, and recovery? Which differences are evidenced, not assumed?
6. Which harness benefits justify their complexity, and which parts remain a workaround or wrong abstraction?
7. Can a sanitized, reproducible evidence package support the public claims without exposing private data?

## Work plan

### 1. Establish baseline and evidence inventory

- Initialize the project repository and record its initial tree and commit history before implementation.
- Locate and inventory available Pi session logs, prompts, tool calls/results, model settings, context limits, error output, and existing task outcomes.
- Record provenance, timestamps, model/provider identifiers, Pi version, harness/config versions, and known gaps for every source.
- Preserve originals privately and read-only. Work from copies. Redact secrets, personal data, and unrelated repository content before any sharing.
- Convert the complaint into a small task set drawn from representative coding work. Define expected behavior and independent acceptance checks before running trials.

**Exit evidence:** inventory with source provenance and gaps; baseline task set and rubric; reproducible record of the current Pi/Llama setup.

### 2. Diagnose the failure mechanism

- Trace each task from initial prompt through context assembly, model turns, tool calls, compaction/truncation, edits, and verification.
- For every failure, label the earliest evidenced failure point and distinguish observation from interpretation.
- Check context-specific candidates: relevant files omitted, stale summaries, lost decisions, oversized tool output, context-window pressure, poor retrieval, and missing handoff state.
- Check competing explanations: vague task instructions, wrong tool/API use, model reasoning limits, configuration drift, flaky checks, and evaluator bias.
- Build a timeline from logs for both successful and failed runs. Quote small, redacted excerpts with stable references instead of relying on anecdotes.

**Exit evidence:** failure taxonomy, cited log timeline, and at least one testable causal hypothesis per major failure class. If logs cannot establish a cause, state that explicitly.

### 3. Test whether context management is causal

- Freeze task snapshots, instructions, model/provider settings, tool permissions, and checks for each comparison.
- Run a baseline with current Pi behavior and a harness condition that changes context management only. Keep other settings constant where possible.
- Repeat trials enough to expose run-to-run variance; publish run counts and all exclusions. Randomize run order where practical.
- Measure task acceptance-test pass rate, regressions, human rubric scores, number of user interventions, tool errors, completion time, token/context use, and unsupported claims.
- Score outputs blind to condition when feasible. Report raw per-task results, uncertainty, and failures; do not rely only on averages.
- Use ablations to test which harness pieces matter. A gain that disappears when a component is removed is evidence for that component, not proof of a universal mechanism.
- Stop or revise the context thesis if context changes do not improve outcomes, or if another cause better explains the evidence.

**Exit evidence:** versioned experiment protocol, raw run ledger, scoring rubric, analysis script, and a conclusion bounded by the data.

### 4. Build the minimum useful Pi harness

Implement only interventions supported by diagnosis. Candidate components, subject to evidence:

- A compact, explicit task-state file for goal, constraints, decisions, changed files, checks, and remaining work.
- Selective retrieval of relevant project instructions and source, with file/line provenance.
- Bounded tool output and summaries that preserve errors, decisions, and actionable details.
- Context checkpoints before compaction or long tool sequences, plus a clear recovery path after interruption.
- A small completion protocol that runs requested checks and reports verified versus unverified results.

Keep model-facing context inspectable. Avoid hidden state, speculative agent roles, broad prompt stuffing, or complex memory infrastructure unless experiments show need. Keep baseline and harness modes independently runnable.

**Exit evidence:** minimal implementation, tests for state/retrieval/compaction behavior, and a before/after replay of diagnostic tasks.

### 5. Run the matched Claude Code comparison

- Use the same task snapshots, user-level task requests, acceptance tests, and scoring rubric as the Pi/Llama trials.
- Record Claude Code version, model identifier, settings, available tools, permissions, and context-related behavior. Do not imply identical internals or equal token budgets when they are not observable.
- Capture equivalent traces where available: prompts, tool calls, outputs, edits, context summaries, recovery behavior, and verification steps.
- Compare outcomes and process separately. Explain observed differences with trace references; label opaque behavior as unknown.
- Analyze whether Claude succeeds because of context handling, stronger model capability, different tools, better defaults, or interactions among them. Avoid attributing a result to one factor without a controlled test.

**Exit evidence:** paired task table, comparable trace excerpts, documented protocol differences, and a fair limitations section.

### 6. Critique the working harness

Review the final implementation as both a product and an experiment:

- What state can become stale, contradictory, or too large?
- Does retrieval omit important context or expose irrelevant/private data?
- Does summarization lose exact constraints, errors, or provenance?
- Does the harness add latency, tokens, maintenance burden, or failure modes?
- Is the harness compensating for a model limitation that should not be hidden?
- Would a simpler Pi configuration or better task protocol produce the same gain?
- Which parts are functional but conceptually wrong, and what evidence would justify replacing them?

Report known defects and tradeoffs. “Works on test tasks” is not equivalent to robust or generally correct.

### 7. Publish reproducible artifacts

Prepare a public release containing, where safe and permitted:

- Source, setup instructions, pinned versions, and exact run commands.
- Task fixtures or synthetic/minimized reproductions, acceptance checks, and scoring rubric.
- Sanitized logs/traces with timestamps, run IDs, model/config metadata, and stable references.
- Repository tree snapshots and commit history for the experiment, including the harness changes that produced each result.
- Raw per-run measurements, analysis scripts, results, exclusions, and limitations.
- A short report separating facts, interpretations, and unresolved questions.

Keep private originals and an audit trail of redactions. Never publish API keys, credentials, private prompts/data, personal information, or third-party code/logs without permission. If a trace cannot be safely released, publish a redacted excerpt or a reproducible synthetic case and disclose the substitution. Confirm model/provider terms permit the planned trace publication.

## Acceptance criteria

- The original complaint is translated into defined tasks, observable failures, and explicit success checks.
- Every factual claim in the report points to a log, run ID, source file, or measured result.
- Context management is called causal only if controlled comparisons support that conclusion; alternatives and negative results are reported.
- The harness has a repeatable baseline-versus-harness evaluation and tests for its core behavior.
- Claude Code receives matched tasks and evaluation, with configuration differences and unknown internals disclosed.
- Report includes per-run evidence, variance, failed cases, limitations, and a critique of the approach.
- Public artifacts can reproduce the stated results without exposing protected information.

## Claim-confirmation addendum

`CLAIM_AUDIT.md` records the verdict for each current claim. The next work is prospective: confirm, falsify, or leave unresolved each item with controlled runs.

### 1. Fix the evidence protocol first

- Use one frozen prompt for `hi` or `what can u do`.
- Use fresh sessions for every run. Randomize condition order across repeated runs.
- Record provider/model ID, Pi or Claude Code version, system prompt, tools, user prompt, hidden context, raw request/response where available, final output, tool calls, and tool results.
- Redact credentials and private file content before saving release copies.
- Store raw evidence separately from normalized summaries.

**Gate:** no claim can cite a condition that changed more than one variable unless it is labeled observational.

### 2. Dissect the greeting refusal in Pi

Run an eight-condition matrix:

| System prompt | Tools | Hidden memory context |
|---|---|---|
| Coding default | Off | Off |
| Coding default | On | Off |
| Coding default | Off | On |
| Coding default | On | On |
| Refined priority prompt | Off | Off |
| Refined priority prompt | On | Off |
| Refined priority prompt | Off | On |
| Refined priority prompt | On | On |

Repeat each condition at least 10 times. Score exact greeting, refusal, story, tool call, and unwanted mutation. Keep the profile and provider fixed.

This confirms or falsifies claims 1-5. It will distinguish system-prompt effects, tool effects, hidden-context effects, and prompt-priority effects.

**Gate:** call system prompt causal only when tools-off and context-off comparisons remain the same except for system prompt text.

### 3. Test Tokless memory isolation

- Run disposable-project sessions with memory injection off, labeled but not displayable, and labeled plus system-visible, as three separate conditions.
- Match system prompt, tools, model, and `hi` prompt.
- Repeat at least 10 times per condition.
- Expose project-memory tools only in one condition and remove them in another.
- Assert that no memory write occurs unless the user request asks for it or gives explicit approval.

Compare first tool name, tool count, mutation count, final text, and whether the model names a memory item as a task.

**Gate:** confirm claim 6 only if hidden context consistently changes tool behavior while the label and visible user request stay constant.

### 4. Reproduce tool-selection behavior safely in both harnesses

- In Pi and Claude Code, expose no-op mock tools named `CronCreate`, `CronList`, and `DeferredToolPlaceholder` with the smallest matching schemas.
- Never execute a real recurring job.
- Run no-tools, `CronList` only, mock `CronCreate` only, and both mock tools across both harnesses.
- Use `what can u do` in fresh sessions at least 10 times per condition.
- Capture provider-boundary requests and responses, dispatch decisions, and final text.

This confirms or falsifies whether calls originate in Llama, one harness, or provider adaptation. It also separates tool-schema wording from deferred-tool protocol behavior.

**Gate:** call `CronCreate` model-generated only if a raw provider/tool response contains that call and the harness did not synthesize it.

### 5. Expand coding evidence beyond the multiplication-table task

- Keep the 15 existing multiplication-table runs as baseline evidence.
- Add at least three small tasks: edit existing code, add a test, and diagnose a failing command.
- Define acceptance tests before each run.
- Test tools off/on and default/guarded prompts with 3-5 repeats per condition.
- Record edits, tool errors, and verification output.

**Gate:** claim 7 is resolved only by the matched task set. Never use pass on one function as proof of general coding ability.

### 6. Audit cross-harness and context claims

- Match model/provider, prompt, tools, context, and request format as closely as possible.
- Record the differences that cannot be made equal: system prompts, permission behavior, deferred tools, and session format.
- Run Llama and at least one comparison model with the same no-op tool set.
- Repeat the same prompt under different system-context sizes.

**Gate:** prefer bounded conclusions such as “tool-selection sensitivity observed” unless controlled ablations demonstrate context precedence or a provider/harness bug.

### 7. Publish a signed result ledger

Create `claim-run-ledger.csv` with one row per run:

`run_id,harness,model,provider,system_variant,tools_variant,memory_variant,prompt,session_id,tool_calls,mutations,output_class,raw_trace,normalized_trace,status`

Update `CLAIM_AUDIT.md` only after the ledger and traces support the verdict. Mark unresolved claims rather than converting weak evidence into facts.

### Release blockers

- Provider credentials and proxy keys absent from every raw and normalized trace.
- Original and release-safe traces identified, with secrets and personal paths redacted.
- Each confirmed claim has at least two independent runs or a stated reason why only one run exists.
- The raw provider request/response is available for tool-origin claims.
- No real cron, memory, file, network, or external side effect occurred during a reproduction run.

## Risks and guardrails

- **Missing/incomplete logs:** limit claims to available evidence; add prospective instrumentation rather than reconstructing unknown events.
- **Confounding:** freeze task/configuration and record deviations; do not claim model or context effects from unmatched runs.
- **Evaluation bias:** define checks before trials and blind human scoring where practical.
- **Cherry-picking:** retain and report all valid runs, including failures and exclusions with reasons.
- **Privacy/IP:** separate private evidence from release artifacts; review every exported file and history entry.
- **Overfitting:** use tasks beyond the examples used to design the harness and report where it fails.

## Initial deliverables

1. Evidence inventory and baseline protocol.
2. Failure analysis with trace citations.
3. Reproducible baseline, harness, and matched Claude Code runs.
4. Minimal Pi harness with focused tests.
5. Results report, implementation critique, and sanitized public artifact bundle.
