---
name: writing-plans
description: "Writes the implementation plan for a triaged change: tasks, tiers, tests, callers and checkpoints. Loaded by the build phase at its plan step."
user-invocable: false
---

# Writing Plans

## Overview

Write implementation plans that a fresh executor with no context for our codebase can carry out task by task. Document everything they need: which files to touch, which callers move with each change, the tests, the commands, and what the checkpoint reviewer must prove. DRY. YAGNI. TDD. Every commit green.

Assume the executor is a skilled developer who knows almost nothing about our toolset or problem domain, and does not know good test design very well. Cheaper executors transcribe faithfully but do not notice what the plan left out, so the plan writer owns completeness: the caller sweep, the tests that pin each behaviour, and every decision.

The plan format is what `executing-plans` reads: per-task tier tags pick the executor, the caller table and per-task callers keep each commit green, and the "Reviewer looks at" items brief the checkpoint reviewer's mutations.

This skill is the shipped default plan-writing rulebook. Repo-root `PLAN_WRITING.md`
(or the path `.claude/resistance-engine.json` gives as `overlays.plan_writing`) is an optional overlay only. Strictly apply repo-root overlays; if they contradict this file, the overlay wins.

**Announce at start:** "I'm using the writing-plans skill to create the implementation plan."

**Before you start:** if the work has no triage record (the spec header, the work item or the PR description), load `resistance-engine:triaging-work` first. If triage says the work starts somewhere else, go there.

**Context:** This should be run in a dedicated worktree (created by specifying-work-items).

**Save plans to:** `<plans-dir>/YYYY-MM-DD-<work-item-id>-<work-item-name>.md`
- `<plans-dir>` is `plans_dir` in `.claude/resistance-engine.json`, else `docs/plans`. A user preference overrides it.
- Specs live in `<specs-dir>`: `specs_dir` in `.claude/resistance-engine.json`, else `docs/specs`.

## Checklist

Load each reference at the step that names it, not before.

1. Ingest the approved spec before writing tasks: shell-read it (`ls <specs-dir>/`, then `cat` the file) and keep that command and its output, which the alignment check's auditor asks for as spec-ingestion proof.
2. Verify current repository reality, including whether the target section, file, feature, or prior plan already exists.
3. List open decisions and classify each: a High one goes to the owner before tasks are written; decide a Low or Medium one and record it in the plan's `## Assumptions` table, with what changing it would cost. With no spec, every behaviour the request didn't state is one of these.
4. Count entry paths and apply the sizing rule; propose a split before writing tasks if it fails.
5. Run the caller and test sweep and fill in its table: when the change alters an existing signature, return shape, default, fixture, output or behaviour, load [references/callers.md](references/callers.md). Otherwise the table is one line saying so. Where the repository has an architecture model (its model folder, `docs/architecture` unless the overlay `ARCHITECTURE_DESIGN.md` names another, holds a `.c4` file other than `c4.c4`), also load [references/dependencies.md](references/dependencies.md) and list the planned dependencies.
6. Write tasks in dependency order, each with its tier, the callers that move with it, its "Reviewer looks at" items and, where it adds no tests, what pins it. When the spec requires manual configuration, infrastructure provisioning or third-party credentials, load [references/manual-steps.md](references/manual-steps.md).
7. Decide each task's tests with [references/testing.md](references/testing.md): the RED test code or "no test" with its reason, a REFACTOR step, and the tests the task makes redundant. When a task's tests need mocks, test-only methods or partial fakes, also load [references/testing-anti-patterns.md](references/testing-anti-patterns.md).
8. Place checkpoints. When untrusted input can reach a place that interprets it or acts on it, or a lens of `resistance-engine:assessing-risk` found that it does, load [references/trust-boundary.md](references/trust-boundary.md), add the table and set the header's **Trust boundary** to changed. Then load [references/verification.md](references/verification.md) and run its checks.
9. For Medium and High, assess the written plan's risk before any review: dispatch the `resistance-engine:risk-assessor` agent (`model`: `sonnet` for Medium, `opus` for High, per `resistance-engine:triaging-work`'s "Reviewer models") with the plan's path, the spec's path or "none", the triage line and the repository path. Put its register under `## Risk register`, set **Risk**, and apply its Medium and Low mitigations. If the class is higher than triage recorded, stop for the owner on the High risks before review. A Low plan's **Risk** line is the triage class.
10. Run the self-review in a fork with [references/self-review.md](references/self-review.md). For Medium and High, then run the alignment check with [references/alignment.md](references/alignment.md); the auditor's rubric is [plan-document-reviewer-prompt.md](plan-document-reviewer-prompt.md). Then offer execution handoff.

## Scope Check: Spec simplification and pushback

Before writing tasks, decide whether the approved spec should stay in one plan or be
split into independent plans. Keep related changes in one plan only when they share
the same acceptance surface, verification path, and dependency chain; otherwise shard
them into separate plans before task writing begins. The sizing rule below decides
when a plan is too large.

Resist the urge to solve complexity by writing an increasingly complex plan. If
execution requires edge-case workarounds, non-trivial data-model hacks, or
complex mock setups not defined in the spec, stop and push back on the spec:

> *"The spec requires X, which adds [N tests / a new field / a workaround] to the
> plan. Would it be simpler to [alternative]? That would remove [complexity] from
> the execution."*

Do not silently absorb spec complexity into the plan.

## Open decisions and assumptions

A plan translates decisions; it makes only the ones the owner doesn't need to. Before
writing tasks, list every behaviour question the spec leaves open (with no spec, that the
request leaves open): defaults, what an empty value means, id composition, ordering and
concurrency rules, what happens at each threshold. For each one, name the concrete gates
or thresholds it crosses and what happens at each. Then classify it with
`resistance-engine:assessing-risk`:

- **High:** stop. Take it to the owner with a recommendation, then amend the spec (see
  `specifying-work-items`) so the spec stays the single source of truth; with no spec,
  the work goes back to `design` (`resistance-engine:triaging-work`). Write tasks only
  after the owner has answered.
- **Low or Medium:** decide it, record it in `## Assumptions`, and cite its id in each
  task that relies on it. Medium ones are listed for the owner as *applied unless you
  object*, in the plan and in the hand-off.
- If the list is empty, say so in the plan header (`**Open decisions:** none`).
- Where the spec has a decision register, cite decision ids in the tasks that apply
  them instead of restating the decision.
- A decision that surfaces during execution is a spec gap too: the executor stops,
  and the coordinator classifies it the same way.

**The `## Assumptions` table** comes after the header. Every plan with no spec has one;
a plan with a spec has one when it decided anything. Each row is an unverified call:
what the plan does because nobody said otherwise.

```markdown
## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| A1 | `tags` is appended as the last CSV column | Medium | none | Task 2 and its header test change; after release, anyone reading the CSV by position breaks, so moving it is a breaking change |
| A2 | Tag matching is exact and case-sensitive | Low | `store.py:31` stores tags as entered | Task 1's filter and two tests change; revert |
```

- **Evidence** is the file, symbol, test or command output the call rests on, or `none`.
- **If it changes** says what changing the call later costs: the tasks and tests that
  would change, and what can't be taken back once it ships (an output format others
  read, stored data, anything sent out). This is what lets the owner choose which
  assumptions to check before execution.

Decisions settled in chat and recorded nowhere get lost, and each one found late costs
a plan rewrite and another review round.

## Sizing by rule

Size the plan by rule, never by a number. A size number becomes a target: writers
compress edits to fit a line count and pack tasks to fit a task count, and packed
tasks hide the cross-task interactions that small tasks surface.

**The per-task rule:**
- one behaviour per task;
- at most two core files plus their tests, unless the task is a true atomic change
  that must update every caller together to keep the build green (say so in the task).

**The per-plan rule:**
- at most two entry paths per plan. An entry path is a distinct way the behaviour is
  reached (a request handler, a CLI command, a scheduled job, a tool call). In a
  library or a front end with no such paths, count each public surface instead: an
  exported API, a screen or route, a published event. Count the entry paths the spec
  touches before writing any task.

Let the task count fall out of the per-task rule. If the plan then touches more than
two entry paths, or the task count runs well past about eight, propose a split along
the spec's own seams before writing tasks (for example one plan with no
trust-boundary change and one carrying all of it).

Report the plan's line count and task count in the header. The line count is reported,
never a target: never shorten, summarise or omit an edit to save space.

The split thresholds (two entry paths, about eight tasks) are defaults from field use,
not limits. A repo-root `PLAN_WRITING.md` may set its own from the repo's run records;
it still may not turn them into targets.

## File Structure

Before defining tasks, map out which files will be created or modified and what each one is responsible for. This is where decomposition decisions get locked in.

- Design units with clear boundaries and well-defined interfaces. Each file should have one clear responsibility.
- You reason best about code you can hold in context at once, and your edits are more reliable when files are focused. Prefer smaller, focused files over large ones that do too much.
- Files that change together should live together. Split by responsibility, not by technical layer.
- In existing codebases, follow established patterns. If the codebase uses large files, don't unilaterally restructure - but if a file you're modifying has grown unwieldy, including a split in the plan is reasonable.

This structure informs the task decomposition. Each task should produce self-contained changes that make sense independently.

## Plan Document Header

**Every plan MUST start with this header:**

```markdown
# [Feature Name] Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use resistance-engine:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** [One sentence describing what this builds]

**Architecture:** [the architecture-model elements this plan touches, where the repository has a model; then 2-3 sentences about approach]

**Tech Stack:** [Key technologies/libraries]

**Spec:** [path] — decisions applied: [decision ids, or "none"]

**Open decisions:** none — assumptions: [A1–An in `## Assumptions`, or "none"]

**Size:** [N] tasks, [M] entry paths ([names]), [L] lines (reported, not a target)

**Trust boundary:** [changed — see Trust-boundary table | unchanged]

**Risk:** [Low | Medium | High] — lenses: [names, or "none"]; assumptions: [ids from `## Assumptions`, or "none"]

### Risk & Confidence Assessment

**Confidence:** [N]% — [one-line rationale]

**Complexity Risk:** [Low | Medium | High] — [driving variable, e.g. "three Cosmos
partition-key changes must land atomically"]

**Environmental Risk:** [Low | Medium | High] — [driving variable, e.g. "AWS
STS token exchange untested in this tenant"]

**Main failure modes:** [briefly name the execution-breaking failures, each as a risk-register id]

**Unknown variables** (only when confidence < 95%):
- [explicit list of what is unverified or ambiguous]

---
```

Rules:
- Name the main failure modes that are most likely to break execution.
- Confidence below 95 % **must** name every unknown variable explicitly.
- Medium or High risk ratings **must** name the single driving variable.
- If both risk ratings are Low, justify why the work is mechanically
  straightforward (for example, a single-file local edit with no branching or
  external calls), not merely "simple".
- Complexity and environmental risk are likelihood drivers in
  `resistance-engine:assessing-risk`: a Medium or High rating raises the
  likelihood of the register entries it affects, and confidence below 90%
  does the same. Each main failure mode is a register entry.
- A plan with unresolved unknowns is a guess. Classify each unknown with
  `resistance-engine:assessing-risk`: ask the owner about a High one before
  proceeding; decide a Low or Medium one, add it to `## Assumptions`, and cite
  its id in the task that relies on it.
- Take **Risk** from the spec when there is one. With no spec, classify the
  change with `resistance-engine:assessing-risk` and record the class and lenses
  here. A plan whose class turns out higher than its triage goes back to the
  owner before execution.

After the header come, in order: the **Assumptions** table (when the plan has one), the **Caller and test sweep** table, the
**Planned dependencies** list (where the repository has an architecture model), the
**Trust-boundary table** (when required), the **Checkpoints** table, then the tasks.

## Task Structure

For each task, use one execution goal, a concrete file list, its tier, the callers
that move with it, its "Reviewer looks at" items, and ordered RED → GREEN → REFACTOR
steps that point back to the hard gates below.

````markdown
### Task N: [single execution goal]

**Tier:** fast | standard | strong — [one-line reason]

**Files:**
- Create: `exact/path/to/file.py`
- Modify: `exact/path/to/existing.py:123-145`
- Test: `tests/exact/path/to/test.py`
- Regenerate: `[checked-in generated artifact if required]`

**Callers that move with this task:** [sweep-table rows, e.g. `scripts/backfill.py:17`, `tests/fakes.py:41`; or "none"]

**Reviewer looks at:**
- [decision point] — mutation: [the fault to inject] — killed by: `tests/path/test.py::test_name`
- [decision point] — mutation: [...] — killed by: [...]

**Pinned by:** [only when this task adds no new test for a moved or changed behaviour: per behaviour, the existing test and the assert that pins it, e.g. `tests/test_writer.py::test_retry_stops_at_three` asserts `attempts == 3`]

- Satisfies Spec AC: [List specific Given/When/Then criteria covered]
- Decisions applied: [decision ids from the spec, or "none"]
- **Test retention:** [**Permanent** | **Temporary** — remove before final commit]

- [ ] **Step 1: write RED tests for the happy path, the failure modes and each threshold.**

```python
def test_specific_behavior():
    result = function(input)
    assert result == expected
```

- [ ] **Step 2: run focused RED verification command**

Run: `pytest tests/path/test.py::test_name -v`
Expected: FAIL with "function not defined"

- [ ] **Step 3: write minimal implementation for GREEN**

```python
def function(input):
    return expected
```

- [ ] **Step 4: run the task's tests and the tests of every caller that moved with it**

Run: `pytest tests/path/test.py tests/path/test_caller.py -v`
Expected: PASS

- [ ] **Step 5: regenerate artifacts, rerun exact verification commands, and refactor duplicated wording or structure without weakening gates**

- [ ] **Step 6: commit the finished slice**

```bash
git add tests/path/test.py src/path/file.py
git commit -m "feat: add specific feature"
```
````

### Tier tags

Each task names the cheapest executor tier that can do it safely. Tiers are
model-neutral; a repo-root overlay maps them to models (on Claude: fast = Haiku,
standard = Sonnet, strong = Opus).

- **fast** — mechanical work where the plan gives complete code and exact commands.
- **standard** — the default; breadth work and integration across a few files.
- **strong** — work where a mistake is costly and needs judgement: trust boundaries,
  conditional writes, idempotency, concurrency, and their equivalents elsewhere, such
  as data migrations, money or unit arithmetic, auth and permission checks, and UI
  state shared across async events.

Drop one tier where the plan gives complete code for the task (strong → standard,
except for genuine trust-boundary or conditional-write judgement; standard → fast
where every edit is written out in full). The checkpoint reviewer, not the executor
tier, owns test sufficiency.

### Reviewer looks at

List the decision points in the task that a weak test would let slip: each boundary,
branch, conditional write, default, ordering or trust check. For each, name a
mutation (the fault to inject, such as `>=` to `>`, a dropped filter, a skipped
write) and the test that should kill it. The checkpoint reviewer runs one mutation per
item on a scratch copy, so an item without a killing test is a plan hole: add the
test now.

### Pinned by

"No new tests: existing tests pin it" is a claim to verify, not to assume. When a
task adds no new test for a behaviour it moves or changes, name, per behaviour, the
test and the assert that pins it, and confirm the assert would fail if the behaviour
changed. Behaviour-preserving refactors are where pinning is weakest; if no assert
pins a behaviour, write one in the RED step.

### Code detail by tier (experiment)

- **Always in full:** every RED test, every literal edit in the caller table, and
  every exact command.
- **fast tasks:** complete code for every step.
- **standard and strong tasks:** interfaces (signatures, types, return shapes), the
  RED tests and the caller-table rows are enough; the GREEN implementation may be
  described against those interfaces.

This is an experiment. Record which tasks got interface-only detail, and judge it at
plan end on executor-attributable checkpoint findings and on plan tokens. If
executor-attributable findings rise, give those tiers full code again.

## Strict RED / GREEN / REFACTOR

Which tests each task has, and which it has none, is decided with [references/testing.md](references/testing.md); this section is the step structure.

Resistance Engine relies on Test-Driven Development. Your plan must structurally enforce
this. Never bundle test creation and implementation into the same step.

- **Step A (RED):** A discrete, standalone step that writes *failing* unit and
  integration tests based on the spec's Acceptance Criteria. For refactors,
  explicitly classify each new test as either **Permanent** (behaviour-facing,
  must remain) or **Temporary** (implementation-shape guard used only to drive
  the change).
- **Step B (GREEN):** Only after the RED step is defined, a step implementing the
  minimum code to make those tests pass.
- **Step C (REFACTOR):** Steps to clean up the code and update any legacy tests
  broken by the new implementation. Delete temporary tests, or replace them with
  permanent behaviour-facing tests, and keep only behaviour-facing tests unless
  an implementation detail is itself a deliberate long-term contract.

**Docs-only / config-only branch:**
- For documentation-only or config-only plans, RED and GREEN may be exact verification
  checks rather than new automated product tests.
- **RED:** prove the current state is absent, incorrect, or misleading with exact
  commands such as `grep`, `sed -n`, config readback, or `--help`.
- **GREEN:** make the smallest edit, then rerun the same checks against the real
  metadata, config surface, or rendered file.
- **REFACTOR:** tighten wording or structure and rerun the same checks. Do not invent
  permanent regression tests unless that docs/config surface is already tested in-repo
  or the spec explicitly requires it.

**Test rigour rules:**
- *No smoke tests:* assertions must check specific data values, not merely
  "is not null" or "status 200".
- *Boundary verification:* every plan must include at least one negative test
  (expected failure) to prove the logic catches errors.
- *Thresholds:* test every threshold at, below and above it.
- *Real entry points:* test composed behaviour through the real entry point, not
  only through unit-tested helpers.
- *Isolated state:* every test must use a unique UUID or fresh transaction to
  prevent state pollution between runs.

**Docs in code:** docstrings and comments written by the plan describe the code in
the present tense; they do not narrate the change history.

## Unhappy-path-first planning

**Happy-path-only planning is a failure mode.**

For every significant task in the plan, enumerate the failure modes *before*
writing the happy-path implementation steps:

- What happens if the input is malformed?
- What happens if the network call times out or returns 5xx?
- What happens if a required config value is missing?
- What happens if the operation partially succeeds?

Write tests for at least two of these failure modes per task. Then write the
happy-path implementation.

## Dependency ordering

1. **Data layer first** — migrations, schema changes, raw data models.
2. **Logic layer second** — internal services, utilities, core business logic.
3. **Transport / API / tool layer third** — controllers, routes, MCP tool definitions.
4. **UI / consumer layer last** — if applicable.

Dependencies come before consumers. If Step 4 needs a database field, create it
in Step 1. Never plan a consumer before its dependency exists.

## Every commit green

Each task ends in a commit with the full affected suite passing. For that:

- each task lists the callers that move with it (rows from the sweep table), and its
  verification step runs those callers' tests, not only its own;
- no task consumes something a later task adds; reorder or merge tasks instead;
- a task that changes a shared signature moves every caller in the same commit.

## Checkpoints

Place a checkpoint review every three to five tasks: after cross-cutting changes,
around strong-tier tasks, and at the end of each subsystem. The three-to-five spacing
is a default; a repo-root `PLAN_WRITING.md` may change it, but every task must still
fall under a checkpoint. The coordinator runs
them as described in `executing-plans`.

```markdown
## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 3 | 1–3 | Task 1 items 1–2, Task 3 item 1; full suite (Task 2 is cross-cutting) |
| C2 | 6 | 4–6 | Task 5 items 1–3 (strong); trust-boundary rows 1–2 |
```

Every "Reviewer looks at" item belongs to exactly one checkpoint. Say whether the
checkpoint runs the full suite (only when its tasks were cross-cutting) or the tasks'
focused tests.

## No Placeholders

Every step must contain the actual content an engineer needs. These are **plan failures** — never write them:
- "TBD", "TODO", "implement later", "fill in details"
- "Add appropriate error handling" / "add validation" / "handle edge cases"
- "Write tests for the above" (without actual test code)
- "Similar to Task N" (repeat the code — the engineer may be reading tasks out of order)
- "Update all callers" without a row per caller in the sweep table
- "Existing tests cover it" without naming the test and the assert
- Steps that describe what to do without showing how (code blocks required for RED tests, literal edits and fast-tier code)
- References to types, functions, or methods not defined in any task
- Do not write "preserve existing gates" without naming `### Risk & Confidence Assessment`, `Strict RED / GREEN / REFACTOR`, `Dependency ordering`, `Fail-closed planning contract`, `Unhappy-path-first planning`, and `Alignment check`.
- Do not write "restore vendor sections" without naming the exact headings.
- Do not write "run the tests" without the exact `pytest` command.

## Fail-closed planning contract

If the plan cannot prove user intent or scope, ask one specific clarifying question
before writing steps.

If architecture proof is missing from the spec or verified repository context,
reject the work as `[REJECTED - SPEC INCOMPLETE]` instead of guessing.

Do not invent timeouts, retries, contracts, or fallback behavior unless they are
traceable to the approved spec or the verified repository context.

## Execution Handoff

After the plan passes self-review and the alignment check, hand it to
execution with `executing-plans`. It runs tiered executors per task and checkpoint
reviews from the plan's **Checkpoints** table, or the inline path for a small plan.
When `build` loaded this skill, its next step loads `executing-plans`.

No path may skip ingesting the spec or RED/GREEN/REFACTOR, and no Medium or High plan skips the alignment check.
