---
name: writing-plans
description: "Writes the design document for a triaged change: decisions, tasks, callers and checkpoint groups. Loaded by the build phase at its plan step."
user-invocable: false
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/check-plan.py" *)
---

# Writing Plans

A plan is a design document: the approach and the decisions behind it, the tasks as outcomes, the acceptance criteria each task covers, the callers it moves, and the groups the work is checked in. It holds no code. The executor writes the code and its tests once, on the branch, where they run.

Why no code (#144): plans that carried every edit and test word for word were 40–76% code blocks, so the change was written twice, once in markdown that can't run. Reviewing that code mostly found defects in the plan's own code, not real bugs; code review and checkpoints that break the code found those. And plan code goes stale: once execution learns something, every later task needs adapting.

**Before you start:** if the work has no triage record (the spec header, the work item or the PR description), load `resistance-engine:triaging-work` first. If triage says the work starts somewhere else, go there.

**Overlay:** a repo-root `PLAN_WRITING.md` (or the path `.claude/resistance-engine.json` gives as `overlays.plan_writing`) adds repo rules; where it contradicts this skill, the overlay wins.

**Save plans to** `<plans-dir>/YYYY-MM-DD-<work-item-id>-<work-item-name>.md`. `<plans-dir>` is `plans_dir` in `.claude/resistance-engine.json`, else `docs/plans`; a user preference overrides it. Specs are in `specs_dir`, else `docs/specs`.

## Checklist

Load each reference at the step that names it, not before.

1. Read the approved spec (or, with no spec, the request) in full before writing anything, and carry each of its known issues (`K<n>`) into the design's `## Known issues`, fixed or kept with the reason.
2. Ground the design in the repository: what already exists (the target file, section, feature or an earlier plan), the signatures, schema fields, config wiring and dependencies the design relies on, the test commands, and that no existing file already serves the planned purpose. Read them; don't recall them.
3. List open decisions and classify each by the four kinds under *Open decisions and assumptions*. For a feature's later work item, each spec rule clashing with earlier items' code is an open decision.
4. Count entry paths and apply the sizing rule; propose a split before writing tasks if it fails.
5. Find the callers and the blast radius: when the change alters an existing signature, return shape, default, fixture, output or behaviour, load [references/callers.md](references/callers.md). Otherwise say so in one line. Where the repository has an architecture model (its model folder, `docs/architecture` unless the overlay `ARCHITECTURE_DESIGN.md` names another, holds a `.c4` file other than `c4.c4`), also load [references/dependencies.md](references/dependencies.md) and list the planned dependencies.
6. Write the tasks as outcomes and draw the checkpoint groups. When the spec requires manual configuration, infrastructure provisioning or third-party credentials, load [references/manual-steps.md](references/manual-steps.md).
7. Decide what each task's tests must prove with [references/testing.md](references/testing.md): must-not-change tests first, what each test proves or "no test" with its reason, the refactor, and the tests the task makes redundant. When a task's tests need mocks, test-only methods or partial fakes, also load [references/testing-anti-patterns.md](references/testing-anti-patterns.md).
8. When untrusted input can reach a place that interprets it or acts on it (a model prompt, a query, a shell, a template, a deserialiser, a file path, a regex, including input stored earlier and read back), or a lens of `resistance-engine:assessing-risk` found that it does, load [references/trust-boundary.md](references/trust-boundary.md), add the table and set the header's **Trust boundary** to changed.
9. For Medium and High, assess the written plan's risk before any review: dispatch the `resistance-engine:risk-assessor` agent (`model`: `opus` for Medium and High, or `reviewer_models` in `.claude/resistance-engine.json` per class) with the plan's path, the spec's path or "none", the spec's `## Risk`, known issues and `## Closed risks`, the triage line and the repository path; [references/spec-register.md](references/spec-register.md) says how closed risks carry. Put its register under `## Risk register`, set **Risk**, and apply its Medium and Low mitigations. If the class is higher than triage recorded, stop for the owner on the High risks before review. A new High row stops for the owner and needs a recorded owner decision before execution starts, unless the spec's decision log or accepted risks already decide it. On the High fix route (`resistance-engine:triaging-work`), a High row that only restates the bug's own harm doesn't stop: the owner sees it in the hand-off. Any other High row takes the fix off that route. A Low plan's **Risk** line is the triage class.
10. Run `python3 "${CLAUDE_SKILL_DIR}/scripts/check-plan.py" <plan> --spec <spec>` (without `--spec` when there is none) and fix what it reports. For Medium and High, then run one self-review pass in a fork with [references/self-review.md](references/self-review.md) for what no script can check. Then add `**Alignment:** [APPROVED - READY FOR EXECUTION]` to the header, on a line of its own, in a commit of its own: code review takes the first commit that adds it as the plan's baseline for Closed risks, so don't add it earlier or edit it later. Hand the plan to `executing-plans` (when `build` loaded this skill, its next step does that). A plan phase session (its title `<item> phase: plan`) stops after the Alignment commit instead, where its handover says.

## Scope: one plan or several

Keep changes in one plan only when they share an acceptance surface, a verification path and a dependency chain; otherwise split them before writing tasks. If the spec needs workarounds, data-model hacks or mock setups it doesn't define, ask the owner whether a simpler spec would do, rather than absorbing the complexity. With or without a spec, if the outcome doesn't justify the complexity or the ongoing cost of owning the code, recommend not building it, or solving it without new code, before writing tasks. With a spec, a design that needs more than one document is a missed shard: take it back to `specifying-work-items`' shard step rather than writing a second plan.

## Open decisions and assumptions

You make the design decisions. Before writing tasks, list every question the spec leaves open (with no spec, that the request leaves open): defaults, what an empty value means, id composition, ordering and concurrency rules, what happens at each threshold. For each, name the gates or thresholds it crosses and what happens at each. Then classify it:

- **High:** a decision that changes behaviour the spec doesn't settle, can't be undone cheaply (`resistance-engine:assessing-risk`'s irreversible-change floors), accepts a risk, or binds work beyond this plan (cross-cutting). Stop and take it to the owner with a recommendation; with no spec, the work goes back to `design` (`resistance-engine:triaging-work`), a fix on the High fix route included, unless the decision only restates the bug's own harm. Only a decision that changes behaviour goes on to amend the spec (`specifying-work-items`, "Amending an approved spec"), since the spec holds the intent; a phase session (titled `<item> phase: <phase>`) doesn't amend it but hands the gap back to the spec session, as that section says, and the owner answers there. Write tasks after the amendment's sign-off. The other three kinds are design decisions: the owner decides them in the design, the plan records the decision with the owner's name and date under `## Approach` and they don't amend the spec; raise the plan's **Risk** line to High, and write the tasks that rely on it after that sign-off. A cross-cutting one also becomes a decision record (`resistance-engine:defining-architecture`), with its obligations.
- **Low or Medium:** every other decision. Make it, record it with its reason, and cite it in the tasks that rely on it: a design choice goes under `## Approach`, with the alternative it rejected; an unverified call goes in `## Assumptions`. Medium ones are listed for the owner as *applied unless you object*, in the plan and in the hand-off.
- If nothing was left open, say so in the plan header (`**Open decisions:** none`).
- Cite the spec's decision ids (`D2`, or the latest row superseding it) in the tasks that apply them, not restating them.
- A decision that surfaces during execution is classified the same way: the executor stops on a High one, on the High fix route too, and records a Low or Medium one in the plan.

Don't invent timeouts, retries, contracts or fallbacks: each is a decision, so it is traced to the spec, the repository, or a recorded decision.

**The `## Assumptions` table** comes after `## Approach`. Every plan with no spec has one; a plan with a spec has one when it assumed anything. Each row is an unverified call: what the plan does because nobody said otherwise.

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| A1 | `tags` is appended as the last CSV column | Medium | none | Task 2 and its header test change. Appending is additive; moving the column after release breaks anyone reading the CSV by position, so that would be a High change of its own |

- **Evidence** is the file, symbol, test or command output the call rests on, or `none`.
- **If it changes** says what changing the call later costs: the tasks and tests that would change, and what can't be taken back once it ships. This lets the owner choose which assumptions to check before execution.

## Sizing by rule

Size the plan by rule, never by a number of your own: a size number becomes a target, and packed tasks hide the interactions small tasks surface.

- **Per task:** one behaviour per task, and at most two core files plus their tests, unless the task is an atomic change that must update every caller together to keep the build green (say so in the task).
- **Per plan:** at most two entry paths per plan. An entry path is a distinct way the behaviour is reached (a request handler, a CLI command, a scheduled job, a tool call); in a library or front end, count each public surface instead (an exported API, a screen or route, a published event). Count them before writing any task.

If the plan touches more than two entry paths, or runs well past about eight tasks, propose a split along the spec's own seams before writing tasks (for example one plan with no trust-boundary change and one carrying all of it); with a spec, that split goes back to its shard step. Report the task count in the header; it is never a target. The thresholds are defaults from field use: a repo-root `PLAN_WRITING.md` may set its own from the repo's run records, and still may not make them targets.

**A size limit the owner gives for this work applies.** Quote it in the header, and propose a split to meet it, the same way as above. Never merge tasks, or drop a behaviour, a test or a gate, to fit; when only that would fit, ask.

## The document

The header, because `executing-plans` and the reviewers read these fields:

```markdown
# [Feature Name] Design

> **For agentic workers:** load resistance-engine:executing-plans to carry out this design group by group.

**Goal:** [one sentence]

**Spec:** [path, or "none"] — decisions applied: [decision ids, or "none"]

**Architecture:** [the architecture-model elements this touches, where the repository has a model, or "no model"]

**Open decisions:** none — assumptions: [A1–An, or "none"]

**Size:** [N] tasks in [G] groups, [M] entry paths ([names]); owner's limit: [quoted, or "none"]

**Trust boundary:** [changed — see Trust-boundary table | unchanged]

**Risk:** [Low | Medium | High] — lenses: [names, or "none"]

**Confidence:** [N]% — [one line]; unknowns: [each unverified thing, when below 95%]
```

Take **Risk** from the spec when there is one; with no spec, classify the change with `resistance-engine:assessing-risk`. Each unknown below 95% confidence is classified like an open decision. A plan whose class turns out higher than its triage goes back to the owner before execution; a bug fix is checked for the High fix route first.

Then, in order:

- **`## Approach`:** the design in a few paragraphs, then each decision you made with its reason and the alternative it rejected. Record each **deliberate deferral** (MVP shortcut) there too: a shape left undecided on purpose because it waits on real-world signal, not because deciding it is hard. Give the concrete MVP behaviour the executor builds now, what is deferred, why it is cheap to change later, and its revisit trigger in `## Measuring impact`.
- **`## Known issues`** (when the spec hands any down): each `K<n>`, fixed by a task or kept with the reason.
- **`## Assumptions`** (when there are any, the spec's assumptions about code included) and **`## Must not change`** (the test for each spec `MNC` row, and rows the plan adds, `references/spec-register.md`).
- **`## Callers and blast radius`**, and **`## Planned dependencies`** where the repository has an architecture model.
- **`## Trust-boundary table`** when step 8 requires it, and **`## Risk register`** for Medium and High. Every table under it lists risks and has a Class column, because the plan gate reads them all to find High rows.
- **`## Threat model`** under a High security, privacy or AI lens: the controls in place against the spec's attacker (with no spec, first the attacker, their access and what must never happen; human review of the output counts), the gap each of confidentiality, integrity and availability is left with (or "none"), and a control (file and symbol) and test for each gap, never mechanism without one.
- **`## Measuring impact`** (optional; skip it for pure refactors, docs and internal tooling): the **outcome signal**, the production metric, log or user behaviour that proves the change solved the problem; and a **revisit trigger** for each deliberate MVP shortcut or Medium row in `## Assumptions`, the signal that says to revisit or undo it.
- **`## Checkpoints`**, then the tasks.

Code-level grounding belongs here: signatures, schema fields, config keys, dependencies, file paths. Code doesn't. Exact text is allowed only where it *is* the contract, such as a High trust-boundary check or a stored format: put the line `**Contract:**` with its reason right before the block, and nothing else in a code block.

## Tasks

A task is an outcome, not a script.

```markdown
### Task 3: Notes can be filtered by tag

**Covers:** AC2, AC3 (or `none` with the reason, e.g. a refactor that AC1 already covers)
**Files:** `src/notes/api.py`, `tests/test_api.py`
**Callers:** `scripts/export.py:41` passes the new argument (or "none")
**Decisions:** D2, A1
**Tests:** an exact tag match lists only those notes; an unknown tag lists none; no tag lists all. Removes `test_list_unfiltered`, which the no-tag test covers.
**After:** Task 2 (only when order matters)
```

- **Covers** names the spec's acceptance criteria (`AC`, `MNC` ids) the task makes true. Every criterion is covered by some task.
- **Tests** says what the tests must prove, from the criteria and the failure modes (malformed input, a timeout or 5xx, missing config, partial success), not their code. For each task that changes behaviour, test at least two of them, at least one a negative test; each threshold is tested at, below and above it; composed behaviour through the real entry point; each test uses its own data or transaction.
- **After** says what the task must follow, only where order matters: dependencies come before consumers (data, then logic, then transport, then UI), and no task consumes something a later task adds. A task that changes a shared signature moves every caller in the same commit.

The executor refactors each task once its tests pass, without weakening a test or gate, and writes docstrings and comments in the present tense, not as change history.

## Checkpoints

A checkpoint closes a **group**: the tasks between two checkpoints that share files and decisions, usually three to five. Draw groups by shared context, since one executor carries out a whole group; put a group boundary after a cross-cutting change and around a trust-boundary change. The size is a default a repo-root `PLAN_WRITING.md` may change, but every task falls in exactly one group. `executing-plans` runs them.

```markdown
## Checkpoints

| Group | Tasks | Shared context | Full suite |
|---|---|---|---|
| G1 | 1–3 | the store's read path and its fixtures | no |
| G2 | 4–6 | the export command; Task 5 is cross-cutting | yes |
```

## No gaps

The executor fills a gap by guessing, so these are plan failures: "TBD", "TODO", "implement later", "add appropriate error handling", "handle edge cases"; "update all callers" without naming each caller; a type, function or field no task defines and the repository doesn't have; a task with no acceptance criterion and no reason. Deferring something because it is inconvenient or unexamined is a gap. A deliberate deferral recorded under `## Approach` is not: its MVP behaviour is concrete, undoing it is cheap, and the decision waits on a named signal.

If the plan can't establish the user's intent or scope, ask one specific question before writing tasks. If neither the spec nor the repository shows the architecture the plan needs, reject the work as `[REJECTED - SPEC INCOMPLETE]` rather than guessing.
