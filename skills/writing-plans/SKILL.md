---
name: writing-plans
description: "Writes the implementation plan for a triaged change: tasks, tiers, tests, callers and checkpoints. Loaded by the build phase at its plan step."
user-invocable: false
---

# Writing Plans

A plan is what a fresh executor, who knows little of this codebase, carries out task by task. Cheaper executors transcribe faithfully but don't notice what the plan left out, so the plan writer owns completeness. `executing-plans` reads the format: tier tags pick the executor, caller rows keep each commit green, "Reviewer looks at" items brief the checkpoint reviewer.

**Before you start:** if the work has no triage record (the spec header, the work item or the PR description), load `resistance-engine:triaging-work` first. If triage says the work starts somewhere else, go there.

**Overlay:** a repo-root `PLAN_WRITING.md` (or the path `.claude/resistance-engine.json` gives as `overlays.plan_writing`) adds repo rules; where it contradicts this skill, the overlay wins.

**Save plans to** `<plans-dir>/YYYY-MM-DD-<work-item-id>-<work-item-name>.md`. `<plans-dir>` is `plans_dir` in `.claude/resistance-engine.json`, else `docs/plans`; a user preference overrides it. Specs are in `specs_dir`, else `docs/specs`.

## Checklist

Load each reference at the step that names it, not before.

1. Ingest the approved spec before writing tasks: shell-read it (`ls <specs-dir>/`, then `cat` the file) and keep that command and its output, which the alignment check's auditor asks for as spec-ingestion proof.
2. Verify current repository reality, including whether the target section, file, feature, or prior plan already exists.
3. List open decisions and classify each: a High one goes to the owner before tasks are written; decide a Low or Medium one and record it in the plan's `## Assumptions` table, with what changing it would cost. For a later item of a release, so is each clash of its spec with earlier items' code.
4. Count entry paths and apply the sizing rule; propose a split before writing tasks if it fails.
5. Run the caller and test sweep and fill in its table: when the change alters an existing signature, return shape, default, fixture, output or behaviour, load [references/callers.md](references/callers.md). Otherwise the table is one line saying so. Where the repository has an architecture model (its model folder, `docs/architecture` unless the overlay `ARCHITECTURE_DESIGN.md` names another, holds a `.c4` file other than `c4.c4`), also load [references/dependencies.md](references/dependencies.md) and list the planned dependencies.
6. Map the files to create or modify: one responsibility each, files that change together kept together, split by responsibility rather than layer, and the codebase's own patterns followed (split a file the plan touches only when it has grown unwieldy, never restructure beyond the change). Then write tasks in dependency order, each with its tier, the callers that move with it, its "Reviewer looks at" items and, where it adds no tests, what pins it. When the spec requires manual configuration, infrastructure provisioning or third-party credentials, load [references/manual-steps.md](references/manual-steps.md).
7. Decide each task's tests with [references/testing.md](references/testing.md): the RED test code or "no test" with its reason, a REFACTOR step, and the tests the task makes redundant. When a task's tests need mocks, test-only methods or partial fakes, also load [references/testing-anti-patterns.md](references/testing-anti-patterns.md).
8. Place checkpoints. When untrusted input can reach a place that interprets it or acts on it (a model prompt, a query, a shell, a template, a deserialiser, a file path, a regex, including input stored earlier and read back), or a lens of `resistance-engine:assessing-risk` found that it does, load [references/trust-boundary.md](references/trust-boundary.md), add the table and set the header's **Trust boundary** to changed. Then load [references/verification.md](references/verification.md) and run its checks.
9. For Medium and High, assess the written plan's risk before any review: dispatch the `resistance-engine:risk-assessor` agent (`model`: `sonnet` for Medium, `opus` for High, per `resistance-engine:triaging-work`'s "Reviewer models") with the plan's path, the spec's path or "none", the triage line and the repository path. Put its register under `## Risk register`, set **Risk**, and apply its Medium and Low mitigations. If the class is higher than triage recorded, stop for the owner on the High risks before review. A Low plan's **Risk** line is the triage class.
10. Run the self-review in a fork with [references/self-review.md](references/self-review.md). For Medium and High, then run the alignment check with [references/alignment.md](references/alignment.md); the auditor's rubric is [plan-document-reviewer-prompt.md](plan-document-reviewer-prompt.md). Then hand the plan to `executing-plans` (when `build` loaded this skill, its next step does that). Every path keeps the spec ingestion and RED/GREEN/REFACTOR, and no Medium or High plan skips the alignment check.

## Scope: one plan or several

Keep changes in one plan only when they share an acceptance surface, a verification path and a dependency chain; otherwise split them before writing tasks. If the spec needs workarounds, data-model hacks or mock setups it doesn't define, ask the owner whether a simpler spec would do, rather than absorbing the complexity.

## Open decisions and assumptions

A plan translates decisions; it makes only the ones the owner doesn't need to. Before writing tasks, list every behaviour question the spec leaves open (with no spec, that the request leaves open): defaults, what an empty value means, id composition, ordering and concurrency rules, what happens at each threshold. For each one, name the concrete gates or thresholds it crosses and what happens at each. Then classify it with `resistance-engine:assessing-risk`:

- **High:** stop. Take it to the owner with a recommendation, then amend the spec (`specifying-work-items`, "Amending an approved spec") so the spec stays the single source of truth; with no spec, the work goes back to `design` (`resistance-engine:triaging-work`). Write tasks only after the owner has answered.
- **Low or Medium:** decide it, record it in `## Assumptions`, and cite its id in each task that relies on it. Medium ones are listed for the owner as *applied unless you object*, in the plan and in the hand-off.
- If the list is empty, say so in the plan header (`**Open decisions:** none`).
- Cite the spec's decision ids (`D2`; for a superseded row, its newest successor) in the tasks that apply them, not restating them.
- A decision that surfaces during execution is a spec gap too: the executor stops, and the coordinator classifies it the same way.

Don't invent timeouts, retries, contracts or fallbacks: each is a decision, so it is traced to the spec, the repository, or a row in `## Assumptions`.

**The `## Assumptions` table** comes after the header. Every plan with no spec has one; a plan with a spec has one when it decided anything. Each row is an unverified call: what the plan does because nobody said otherwise.

```markdown
## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| A1 | `tags` is appended as the last CSV column | Medium | none | Task 2 and its header test change. Appending is additive; moving the column after release breaks anyone reading the CSV by position, so that would be a High change of its own |
| A2 | Tag matching is exact and case-sensitive | Low | `store.py:31` stores tags as entered | Task 1's filter and two tests change; revert |
```

- **Evidence** is the file, symbol, test or command output the call rests on, or `none`.
- **If it changes** says what changing the call later costs: the tasks and tests that would change, and what can't be taken back once it ships (an output format others read, stored data, anything sent out). This is what lets the owner choose which assumptions to check before execution.

Decisions settled only in chat get lost; each found late costs a plan rewrite and a review round.

## Sizing by rule

Size the plan by rule, never by a number: a size number becomes a target, writers compress edits and pack tasks to fit it, and packed tasks hide the interactions small tasks surface.

- **Per task:** one behaviour per task, and at most two core files plus their tests, unless the task is an atomic change that must update every caller together to keep the build green (say so in the task).
- **Per plan:** at most two entry paths per plan. An entry path is a distinct way the behaviour is reached (a request handler, a CLI command, a scheduled job, a tool call); in a library or front end, count each public surface instead (an exported API, a screen or route, a published event). Count them before writing any task.

Let the task count fall out of the per-task rule. If the plan touches more than two entry paths, or runs well past about eight tasks, propose a split along the spec's own seams before writing tasks (for example one plan with no trust-boundary change and one carrying all of it). Report the line and task counts in the header; the line count is reported, never a target, so no edit is shortened or summarised to save space. The thresholds are defaults from field use: a repo-root `PLAN_WRITING.md` may set its own from the repo's run records, and still may not make them targets.

## Plan header

Every plan starts with this header, because `executing-plans` and the reviewers read these fields:

```markdown
# [Feature Name] Implementation Plan

> **For agentic workers:** load resistance-engine:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** [one sentence]

**Architecture:** [the architecture-model elements this plan touches, where the repository has a model; then 2-3 sentences about approach]

**Tech Stack:** [key technologies]

**Spec:** [path] — decisions applied: [decision ids, or "none"]

**Open decisions:** none — assumptions: [A1–An in `## Assumptions`, or "none"]

**Size:** [N] tasks, [M] entry paths ([names]), [L] lines (reported, not a target)

**Trust boundary:** [changed — see Trust-boundary table | unchanged]

**Risk:** [Low | Medium | High] — lenses: [names, or "none"]

### Risk & Confidence Assessment

**Confidence:** [N]% — [one-line rationale]

**Complexity Risk:** [Low | Medium | High] — [driving variable, e.g. "three partition-key changes must land atomically"]

**Environmental Risk:** [Low | Medium | High] — [driving variable, e.g. "token exchange untested in this tenant"]

**Main failure modes:** [the execution-breaking failures, each as a risk-register id]

**Unknown variables** (only when confidence < 95%):
- [what is unverified or ambiguous]

---
```

- Below 95% confidence, name every unknown; a Medium or High rating names its single driving variable; two Low ratings say why the work is mechanical (a single-file edit with no branching or external calls), not merely "simple".
- Complexity and environmental risk are likelihood drivers in `resistance-engine:assessing-risk`: a Medium or High rating, or confidence below 90%, raises the likelihood of the register entries it affects. Each main failure mode is a register entry. Each unknown is classified like an open decision: High to the owner, Low or Medium to `## Assumptions`.
- Take **Risk** from the spec when there is one; with no spec, classify the change with `resistance-engine:assessing-risk`. A plan whose class turns out higher than its triage goes back to the owner before execution.

After the header come, in order: the **Assumptions** table (when the plan has one), the **Caller and test sweep** table, the **Planned dependencies** list (where the repository has an architecture model), the **Trust-boundary table** (when required), the **Checkpoints** table, then the tasks.

## Task Structure

Each task has one execution goal, its files, its tier, the callers that move with it, its "Reviewer looks at" items, and RED → GREEN → REFACTOR steps.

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

- Satisfies Spec AC: [the Given/When/Then criteria covered]
- Decisions applied: [decision ids from the spec, assumption ids, or "none"]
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

- [ ] **Step 5: REFACTOR without weakening a test or gate, regenerate artifacts, and rerun the exact verification commands**

- [ ] **Step 6: commit the finished slice**

```bash
git add tests/path/test.py src/path/file.py
git commit -m "feat: add specific feature"
```
````

**Tier.** The cheapest executor tier that can do the task safely. Tiers are model-neutral; an overlay maps them to models (on Claude: fast = Haiku, standard = Sonnet, strong = Opus).
- **fast:** mechanical work where the plan gives complete code and exact commands.
- **standard:** the default; breadth work and integration across a few files.
- **strong:** a mistake is costly and needs judgement: trust boundaries, conditional writes, idempotency, concurrency, data migrations, money or unit arithmetic, auth and permission checks, UI state shared across async events.

Drop one tier where the plan gives complete code (strong → standard, except for real trust-boundary or conditional-write judgement; standard → fast where every edit is written out). The checkpoint reviewer, not the executor tier, owns test sufficiency.

**Reviewer looks at.** The decision points a weak test would let slip: each boundary, branch, conditional write, default, ordering or trust check. For each, name a mutation (`>=` to `>`, a dropped filter, a skipped write) and the test that should kill it. The checkpoint reviewer runs one mutation per item on a scratch copy, so an item with no killing test is a plan hole: add the test now.

**Pinned by.** "Existing tests pin it" is a claim to verify. When a task adds no test for a behaviour it moves or changes, name per behaviour the test and assert that pin it, and confirm the assert would fail if the behaviour changed. Behaviour-preserving refactors are where pinning is weakest; if nothing pins a behaviour, write a test in the RED step.

**Code detail by tier (experiment).** Every RED test, every literal caller edit and every command is written in full. Fast tasks get complete code for every step. Standard and strong tasks may describe GREEN against the interfaces (signatures, types, return shapes) the RED tests fix. Record which tasks got interface-only detail, and judge it at plan end on executor-attributable checkpoint findings and plan tokens; if those findings rise, give those tiers full code again.

## RED / GREEN / REFACTOR

[references/testing.md](references/testing.md) decides which tests each task has; this is the step structure. Test-writing and implementation are separate steps, because a test written with its code can't show that it fails for the right reason.

- **RED:** a step that writes failing tests from the spec's acceptance criteria. In a refactor, mark each new test **Permanent** (behaviour-facing) or **Temporary** (a shape guard that drives the change).
- **GREEN:** the minimum code to pass them.
- **REFACTOR:** clean up, fix legacy tests the change broke, and delete or replace Temporary tests unless the detail they pin is a deliberate contract.
- **Docs or config only:** RED and GREEN are exact checks (`grep`, `sed -n`, config readback, `--help`) that show the current state is wrong and then right; add a regression test only where that surface is already tested or the spec asks.

What the tests prove:
- assertions check specific values, not "not null" or "status 200";
- before the happy-path steps of each task that changes behaviour, list its failure modes (malformed input, a timeout or 5xx, missing config, partial success) and test at least two of them, at least one a negative test; docs and config tasks follow the docs-only rule above;
- each threshold is tested at, below and above it;
- composed behaviour is tested through the real entry point, not only through helpers;
- each test uses its own data or transaction, so runs don't pollute each other.

Docstrings and comments the plan writes describe the code in the present tense, not the change history.

## Order and green commits

Order tasks so dependencies come before consumers: data (migrations, schema, models), then logic, then transport (routes, tool definitions), then UI. Each task ends in a commit with the affected suite passing:
- its verification runs the tests of the callers that move with it, not only its own;
- no task consumes something a later task adds; reorder or merge tasks instead;
- a task that changes a shared signature moves every caller in the same commit.

## Checkpoints

Place a checkpoint review every three to five tasks: after cross-cutting changes, around strong-tier tasks, and at the end of each subsystem. The spacing is a default a repo-root `PLAN_WRITING.md` may change, but every task falls under a checkpoint. `executing-plans` runs them.

```markdown
## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 3 | 1–3 | Task 1 items 1–2, Task 3 item 1; full suite (Task 2 is cross-cutting) |
| C2 | 6 | 4–6 | Task 5 items 1–3 (strong); trust-boundary rows 1–2 |
```

Every "Reviewer looks at" item belongs to exactly one checkpoint. Say whether the checkpoint runs the full suite (only when its tasks were cross-cutting) or the tasks' focused tests.

## No placeholders

Each step holds the content the executor needs, because an executor fills a gap by guessing. These are plan failures:
- "TBD", "TODO", "implement later", "add appropriate error handling", "handle edge cases";
- "write tests for the above" without the test code, or "run the tests" without the exact command;
- "similar to Task N" (repeat the code: tasks may be read out of order);
- "update all callers" without a sweep row per caller, or "existing tests cover it" without the test and assert;
- a step that says what to do without showing how (RED tests, literal edits and fast-tier code are code blocks);
- a type, function or method no task defines.

If the plan can't establish the user's intent or scope, ask one specific question before writing steps. If neither the spec nor the verified repository shows the architecture the plan needs, reject the work as `[REJECTED - SPEC INCOMPLETE]` rather than guessing.
