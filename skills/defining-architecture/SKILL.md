---
name: defining-architecture
description: Decides an epic's architecture as a LikeC4 model, changes the model when a later stage asks, or baselines a repo. Run directly, or loaded by design.
---

# Defining Architecture

**Before you start:** for a run that serves a change (not a baseline), if the work has no triage record, load `resistance-engine:triaging-work` first.

## Overview

This skill keeps a target C4 model of the repository in the model folder and amends it. The model folder holds the LikeC4 `.c4` files, `known-gap.json`, the records (`decisions/`, `contracts/`, `changes/`, `coverage.json`) and the generated documents (`generated/`). There is no `architecture.md`.

**Core principle:** every run is a reviewed amendment to a model that is checked against the code. Every judgement goes into a validated record, every run that is not waived leaves one change file, and the owner approves from the generated documents. Nothing is decided in prose alone, nothing is approved in one step (the light path joins only steps 4 to 6, and `[ARCH-APPROVED]` still stands alone), and no breach is accepted without `check` reporting it and the owner accepting it.

## Entry gates

| Run | Gate |
|---|---|
| Epic run: an epic needs its architecture | The epic has `[EPIC-APPROVED]`; otherwise finish `specifying-epics` first |
| Later-stage run: a later stage (`planning-features`, `specifying-features`, `specifying-work-items`, `writing-plans`, the code review before a merge, or `ship`) needs the model changed | The model is approved: every file in `changes/` has a non-null `approved` (approval is that field, not an `[ARCH-APPROVED]` marker in a file), and the asking stage has written a diff request. A request that looks wrong still gets a run: it is refused at step 2c, after `check` |
| Baseline run: a repository is onboarded with no model | None |

## Ownership

This skill owns the model folder's content and changes no code. Outside the model folder it writes only a waiver entry in the epic's decision log (when an epic run is waived), the append-only work-item notes, and its before copies, which are never committed. Filling `close_by` on gap entries belongs to `planning-features`; removing a stale gap entry belongs to the branch that fixed the breach, or to `specifying-features` at a feature's close. Merging, branching and feature planning belong to later stages.

## Steps

One step at a time: except on the light path, each step is its own reply, ending in that step's approval question (step 3, which writes the draft, asks nothing and opens step 4's reply), and nothing from the next step is sent with it, so the owner approves each from what is written. Except on the light path, a step with nothing to decide (no cross-cutting decision, no new gap entry) is still presented on its own. An approval covers the step it answers, nothing more. A deadline, the change's size or an earlier sign-off doesn't remove a step's work: `check` still runs, records are still written, and review still comes before `[ARCH-APPROVED]`. Load each file at its step.

**Light path:** in a later-stage run, run `light` (`references/tools.md`) after the last `change` of step 3. Take the light path only when all of these hold: `light` prints `light`; the class is Low or Medium (a run with no triage record is High); the diff request quotes the owner's recorded choice (who, when, and where it was recorded); 2a found nothing; no baseline was needed; 2c refused nothing. Then present steps 4 to 6 as one reply with one approval (`references/amendment.md`). Otherwise each step is its own reply.

1. **Assumptions surface** (load [`references/ARCH_STANDARDS.md`](references/ARCH_STANDARDS.md)). Your first output is this and nothing else: the trigger and its gate; required or waived (epic run); the overlay's values or defaults, `roots` included; the `deps-command`; for an epic run, the capabilities. No options and no design. Before writing it, run the `deps-command` and read the repository modules from the dependency file, so `roots` (or the shared prefix) can be checked; an overlay error stops the run here. Anything missing stops the run.
2. **Baseline check** (load [`references/tools.md`](references/tools.md) and [`references/amendment.md`](references/amendment.md)): `check`, then 2a (is the model current?), 2c (does a later-stage request stand?), 2b (how much to baseline? load [`references/baseline-run.md`](references/baseline-run.md); a baseline run asks nothing and loads it here).
3. **Write the draft amendment** (load [`references/records.md`](references/records.md)): the files first, then `change`, coverage, `export`, `check`, `architecture-docs build`, and in a later-stage run `light`. Nothing is presented before this step has run, and it asks nothing: its result opens step 4's reply, or the light path's one reply.
4. **Cross-cutting decisions,** presented from the written records.
5. **The diff,** presented from the generated change document and area documents.
6. **The known gap,** from the written `check`.
7. **Review and approval:** the self-review in a fork (load [`references/self-review.md`](references/self-review.md), with [`references/ARCH_REVIEW_MANIFEST.md`](references/ARCH_REVIEW_MANIFEST.md) and [`references/ARCH_RUBRIC.md`](references/ARCH_RUBRIC.md)), then the independent audit and the owner's `[ARCH-APPROVED]` (load [`references/audit.md`](references/audit.md) once the self-review passes).

## Rules

**Every run is an amendment** to whatever is in the model folder. The first run amends an empty model. The model folder is empty when it is absent or holds no `.c4` file other than `c4.c4`.

**When an epic run is required.** Always, unless the owner agrees from the epic's capabilities both that the epic ships as one feature and that no module is expected to be reached from two or more entry paths. A waiver is written in the epic's decision log and the work-item note, and the run stops: no change file, no review-log entry.

**Baseline before target.** A run whose touched groups are not modelled first records what the code *is* (`references/baseline-run.md`), as its own diff with its own change file and `[ARCH-APPROVED]`. Only then does the outer diff turn it into what the code should be.

**Drift is a finding, never a quiet edit.** For each step 2a finding, recommend one allowed outcome and let the owner decide:
- a `code` value that matches no module: update it to describe what is;
- a breach not in the gap file: a gap entry with a reason, so the target stands (the default), or a target change in this run's diff with its own reason;
- a gap entry that no longer matches: remove it.

Adding a relationship because the code now has the import makes the drift legal without a decision. Don't.

**Every finding and every question carries a recommendation,** so the owner decides between answers rather than from a blank.

**Judgement goes into records.** A decision is a record in `decisions/`, a cross-cutting decision is a decision with `obligations`, an open question or an improvement you see and do not make is a hole or a proposed decision, binding the elements it concerns, so it appears in the improvement list. Never leave one in a reply, a note or prose only.

**Cross-cutting decisions are taken whole.** A decision with `obligations` is decided once for every part it binds; a principle binds the whole system. A request to change part of one, or to change it for one bound element, is refused.

**A decided target is recorded.** A target the owner states during a run is never deferred unrecorded: in an epic or later-stage run it is part of the diff; in a standalone baseline run it is the recommended answer to the decided-targets question and becomes the first amendment (`references/baseline-run.md`).

**`check` runs every time.** Every run quotes a fresh `check` in its change file, even when the model did not change and even when the request is refused. No run ends before step 2 has run `check` on a non-empty model.

**The tools are the source.** `check` finds breaches, `cycles` chooses what a cycle leaves out, `change` writes the change file, `architecture-docs build` writes the documents (`references/tools.md`). Comparing imports with the model by hand, or hand-writing a change file, is never a substitute.

**What the owner approves from:** the generated documents (`references/amendment.md`), never the record files or your own summary.

**A change file is never edited after its run is approved** (`references/records.md`).

**Approval.** `[ARCH-APPROVED]` comes only after self-review and the independent audit have passed, and only from the owner. A run is not finished until the owner has given it.

## Hard rules

- No new product rules: a rule gap goes back to the epic.
- Every Must rule has exactly one owning element, in an epic run and in any run on a model that already assigns `rules`.
- Every breach `check` reports is in `known-gap.json` with a reason; none is allowed silently and none is fixed by changing code.
- Inside the coverage, every module `check` lists as unmapped is mapped or listed in `coverage.json` `unmapped` with a reason.
- No mechanism detail: no functions, schemas, field lists or algorithms.
- The model loads with no errors and uses the shipped `c4.c4` unchanged.
- No code file is changed.

## Review log

Each review round is logged with the append CLI, to the repository's review log unless told otherwise (`references/self-review.md` and `references/audit.md` give the loop):

```bash
python <skills-dir>/recording-runs/scripts/review-log.py append --item-id <id> --skill defining-architecture --phase ARCH_REVIEW --round <n> --verdict APPROVED|REJECTED --orchestrator <model> --reviewer-model <model> --independence self --reason "<reason>" [--finding <severity>:<kind>:<text> ...]
```

The audit uses `--phase INDEPENDENT_AUDIT`, `--independence fresh-context` and `--risk-class`. `<reason>` starts `epic`, `later-stage: <stage>` or `baseline`. Severities are `critical`, `important`, `minor`; kinds include `model-drift`, `deps-defect` and `unsourced` beside the shared ones.

## Handoff

An epic run hands off to `planning-features`, or straight to `specifying-features` for an epic the owner agrees ships as one feature. A later-stage run hands back to the stage that asked. A standalone baseline run (a repository with no model) ends after its decided-targets question and any first amendment. A nested baseline asks nothing: after its `[ARCH-APPROVED]` it hands back to the outer run at step 3, and the targets the epic or the request states go in the outer run's diff.

A run the owner started here (a standalone baseline) ends here: load `resistance-engine:recording-runs` and write the run record before your final message. A run nested in another phase writes none; the skill that ends that run writes it.
