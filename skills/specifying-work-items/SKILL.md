---
name: specifying-work-items
description: Writes the spec for one work item, with gates set by its risk class. Loaded by the design phase.
user-invocable: false
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/check-spec.py" *)
---

# Specifying Work Items

**Before you start:** if the work has no triage record (the spec or epic header, the plan's **Risk** line, the work item or the PR description), load `resistance-engine:triaging-work` first. If triage says the work starts somewhere else, go there.

## Overview

The spec is the work item's **intent**: the problem, the slices it ships in, the behaviour rules, the acceptance criteria, what must not change, what it relies on, its risks and its non-goals. It is what the owner signs. How the change is built (approach, mechanics, file-level grounding, the places each trust rule applies, tasks) is the design document `writing-plans` writes (#162). A spec that holds design goes stale the moment planning or code learns something, and each stale line costs an amendment and a sign-off.

Load only the companion files needed for the current stage:
- always load this `SKILL.md`
- load [`references/visual.md`](references/visual.md) only for the standalone visual-companion path (step 1)
- load [`references/standards.md`](references/standards.md) during `## Assumptions surface` for explicit early-risk signals; otherwise load it before drafting a spec body
- load [`references/shards.md`](references/shards.md) at step 3, for every work item
- load [`references/grounding.md`](references/grounding.md) before the spec body; its Explore subagent runs when the work changes existing code (step 10)
- load [`references/spec-template.md`](references/spec-template.md) when you write the spec (step 10), and for High once the assumptions surface is approved (step 9)
- load [`references/self-review.md`](references/self-review.md) only after a written spec exists, and [`references/audit.md`](references/audit.md) once the self-review passes (step 11). `SPEC_REVIEW_MANIFEST.md` and `SPEC_RUBRIC.md` are required only after a written spec exists.

Inventing headings such as "Rapid Spec Drafting", "Pressure-Test Protocol", or "Plan-Gate Protocol" is a common mistake.

Save specs to `<specs-dir>/YYYY-MM-DD-<work-item-id>-<work-item-name>.md`, where `<specs-dir>` is `specs_dir` in
`.claude/resistance-engine.json`, else `docs/specs`.

Repo-root `SPEC_DESIGN.md` (or the path `.claude/resistance-engine.json` gives as `overlays.spec_design`),
[`SPEC_REVIEW_MANIFEST.md`](references/SPEC_REVIEW_MANIFEST.md), and [`SPEC_RUBRIC.md`](references/SPEC_RUBRIC.md) are
optional overlays only. They may tighten or extend these defaults. They may not weaken them. Apply repo-root overlays
strictly when present; if they contradict this file, the overlay wins.

## Checklist

1. First reply, by class. High: before the spec body, return only the current gate output: `## Assumptions surface` plus blockers or blocking questions (step 9). Medium: with no High blocker, write the whole spec in one pass with its defaults (step 9); stopping after the assumptions surface would ask the owner to approve calls that Medium decides and lists.
    For clearly visual layout/mockup/comparison requests, you may send the standalone visual-companion offer before `## Assumptions surface`: its wording and rules are in [`references/visual.md`](references/visual.md); read only its `## The offer` section until the person accepts.
    For clearly visual layout/mockup/comparison requests with no visible blocker, no external fetch/dependency assumption, and no untrusted-input ingestion, send the standalone visual-companion offer before loading `references/standards.md` or widening repository inspection.
    If the request already exposes security, privacy, permissions, data-sharing, source-of-truth, or approval blockers, skip the visual offer and start with `## Assumptions surface`.
2. Ingest Standards: Load [`references/standards.md`](references/standards.md) during `## Assumptions surface`
    when the request already exposes auth, privacy, data-sharing, external
    fetches, new dependency assumptions, untrusted-input ingestion, or
    retention/storage concerns; otherwise load it before drafting a spec body.
3. Explore repository context before trusting the request. Before the first approved section (Medium: before the spec body, whose grounding subagent does the wide reading), inspect only the files needed to verify the currently exposed blockers, scope, or current-stage instructions.
    Until then, do not widen inspection to tests, scripts, repo guides, or historical design docs unless one is the direct source of truth for the claim being checked.
    Do not treat experiment reports, round logs, or investigation writeups as first-pass grounding unless the user explicitly asks for that history or a benchmark claim cannot be verified from live source.
    If implementation already exists before design, stop. Do not retrofit a minimal spec around the current solution.
    Always load [`references/shards.md`](references/shards.md) here: it says whether the item is a shard of a feature (one that names a feature with no approved design listing it stops here and goes to `specifying-features`) and holds the shard triggers step 8 applies.
4. Surface High-risk ambiguities as blocking questions before drafting the spec body. Where an existing control with no test answers one, offer a preparatory test with them (`resistance-engine:assessing-risk`, closed risks).
5. Interrogate assumptions before clarifying questions. Before designing a solution, check the work is worth owning at all: weigh the user outcome against the upfront and ongoing maintenance cost, and recommend doing nothing, or solving it without code, when the value doesn't justify it.
6. Ask targeted clarifying questions about business logic only after risks are cleared, so the answers aren't spent on a design the risks would change.
7. Surface every assumption as VERIFIED (with repository evidence) or UNVERIFIED, and give each an assumption-log entry from `resistance-engine:assessing-risk` (id, class, evidence, undo). Only High UNVERIFIED assumptions block; Low and Medium ones carry a default, and Medium ones are listed for the owner as *applied unless you object*.
8. The shard step always runs, before the body: apply the triggers in [`references/shards.md`](references/shards.md) and record the result in the header's `**Shards:**` line (`one document` and why, or this item's place in its feature or split). `check-spec.py` fails a spec without it. A fired trigger stops the spec until the split is approved.
9. High: before the first approved section, output only `## Assumptions surface` or blockers, then stop. Do not emit downstream sections such as goals, user stories, architecture, or implementation steps before the first approved section.
    High: after the assumptions surface is approved, read [`references/spec-template.md`](references/spec-template.md), write the rest of the intent in one pass, and the owner approves it once (`[SPEC-APPROVED]`), after the reviews in step 11.
    Medium: write the spec in one pass with the defaults applied, with no first-reply stop and no section approvals;
    the owner reviews the whole spec and its Medium list instead.
10. Write the spec using `## Writing the intent` and [`references/spec-template.md`](references/spec-template.md), its sections and their contents. Before the body, load [`references/grounding.md`](references/grounding.md): when the work changes existing code, dispatch its Explore subagent once the decisions are known and write the body from its report; for greenfield work, run the checks that apply in context.
11. After a written spec exists, run `python3 "${CLAUDE_SKILL_DIR}/scripts/check-spec.py" <spec>`, with `--require "<heading>"` for each section the overlay adds, and fix every error it reports before the fork (its advice is optional). For High, dispatch the `resistance-engine:risk-assessor` agent (`model`: `opus`, or `reviewer_models` in `.claude/resistance-engine.json`; [`references/spec-risk.md`](references/spec-risk.md)). Then read [`references/self-review.md`](references/self-review.md) and follow it: one self-review pass in a fork and its log entry. Then read [`references/audit.md`](references/audit.md): one round of the
     `auditor` at the class's model, with the trial's second auditor (`references/audit.md`), its log entry with `--risk-class`. The audit doesn't replace the self-review, and an
     unlogged round didn't happen. Don't invoke `writing-plans` until the class's gate in rule 6 has passed.
     If a self-review or audit finding, or your own check, raises the class to High, follow `audit.md`'s "When the class rises to High" at once, even mid self-review.

## Core Premise

Every request is guilty until proven innocent: repository evidence must prove its scope, safety, and any supposedly
"simple" framing before design begins. Otherwise assume hidden privacy, auth, or dependency risk.

**Hard rules:**

1. Internal skepticism, external partnership. Interrogate structural and security risk before business logic;
   surface blockers as surgical, consultative questions.
2. Assumption hunting before design. Every implicit assumption is named and stress-tested first.
3. Burden of proof on the requester. A claim about safety, existence, or low risk counts only with repository
   evidence. Without it, the claim is an UNVERIFIED assumption, classified by `resistance-engine:assessing-risk`:
   High blocks; Low and Medium go in the assumption log with a default.
4. Blocking constraints block. A High-risk constraint without a proven mechanism is a blocker, not advice.
5. No de-escalation of High risk. Once you raise a High risk, stop; do not offer a path around it. Low and Medium
   calls are decided, not escalated: the owner is asked only about what a revert can't undo.
6. Planning gate, by the risk class recorded at triage (`resistance-engine:triaging-work`). A High spec proceeds to
   `writing-plans` only with `APPROVED - INDEPENDENT AUDIT` and `[SPEC-APPROVED]`. A Medium spec proceeds once its
   self-review and its audit (on the model `resistance-engine:triaging-work`'s "Reviewer models" names) pass and its
   *applied unless you object* list is in front of the owner; it doesn't wait for an answer. With no triage record,
   classify the work item first.

**No implementation before the gate.** Don't invoke any implementation skill, write any code, scaffold any project, or take any implementation action until you have presented a design and its risk class's gate has passed. This applies to every project, however simple it looks: simple-looking requests are where hidden auth, privacy and dependency assumptions get through.
In this skill, that design is the reviewed intent. For High, `writing-plans` requires `APPROVED - INDEPENDENT AUDIT` and the user's `[SPEC-APPROVED]`. For Medium, it requires a passed self-review, `APPROVED - INDEPENDENT AUDIT` and the presented *applied unless you object* list.
The one exception is a test-only preparatory change the owner accepts (`resistance-engine:assessing-risk`, closed risks).

## Writing the intent

The intent serves the owner first: someone who reads the opening once should know why the work exists, what wakes it
up, who it serves, and what changes for them.

1. Lead with the trigger and the problem, and state ownership early: what this item is responsible for, and what
   adjacent items own (say so in `## Non-goals`, not by inference).
2. State behaviour in runtime terms (what users do, what they see, what happens when nothing matches), not backlog
   history. Rules cite the decision ids they apply; acceptance criteria verify rules, never define them first.
3. Keep it short and say each fact once. A line that only says how the change is built belongs in the design: if it
   can change without changing what a user can do or see, it is not intent.

## Deliverable artifact and workflow obligations

Every spec workflow must establish the following before planning:

**Deliverable artifact:** the sections in [`references/spec-template.md`](references/spec-template.md) (step 10), ending with its `## Decision log`.

**Workflow must record / enforce:**

1. **Blocking constraints** — explicit, not advisory. A High constraint without a proven
   mechanism is a blocker (Core Premise rule 4); a Low or Medium one carries a logged default. Surface it in the
   section it constrains rather than a standalone section.
2. **Shard result** — the header's `**Shards:**` line (step 8).
3. **Source-of-truth sync** — the work item is updated with the append-only procedure below before planning begins.
4. **Decision log** — every owner decision, and every default that changes a gate or threshold, is a row in the
   spec's `## Decision log`, in the template's format, so designs, issues and logs cite its id instead of restating it.
5. **Review and audit gate completion** — the self-review, the audit round, the class's approval (rule 6), and their
   log entries complete before handoff to planning.

## Fail-closed ambiguity

When the spec has a High-risk ambiguity (classified with `resistance-engine:assessing-risk`) that repository
inspection cannot resolve:

- Do not invent a resolution, and do not pick the safer-sounding option and proceed.
- Surface it as a **blocking question**. Stop. Do not draft the spec body until it is answered.
- Do not output `Draft Spec`, `MVP`, or any proposed solution while a High-risk ambiguity remains unresolved. A Low or Medium ambiguity is not a blocker: pick a default, log it, and carry on.

High ambiguities include ownership (which component owns this concern?), query scope (does this filter by family,
user, or neither?), data visibility (does this expose records across partitions?) and executor (what runs this
action, and when?).

## Source-of-truth sync

When a spec is completed, approved, or its scope shifts, append a note to the work item; never overwrite its
description. The work item is the canonical source of truth for scope, so a discovery that changes the blast radius,
the subsystems affected or the acceptance criteria goes there too. This is a workflow control: don't emit
`## Source-of-Truth Sync` in the spec unless an overlay requires it.

## Amending an approved spec

**In a phase session** (its title, from `get_session` with no `session_id`, is `<item> phase: <phase>`), load [`references/hand-back.md`](references/hand-back.md) first. Unless the spec header's `**Spec session:**` line on the pushed branch names you, or you are the fallback session (`<item> phase: amendment`), don't amend: hand the gap back as it says. Any other session amends as below.

A spec is approved once its class's gate has passed (rule 6). After that, a change to its intent (a slice, a behaviour
rule, an acceptance criterion, a must-not-change row, a non-goal, or its risk) is an amendment, whoever raises it: the
owner, a design decision that changes behaviour, from `writing-plans`, an executor's spec hole, or code review. A Low or
Medium gap found while planning stays in the plan's `## Assumptions`, as `writing-plans` says, and a design decision
of the other three kinds the owner sees (it can't be undone cheaply, accepts a risk, or is cross-cutting) is recorded
in the design with their sign-off: neither changes the spec. A class that rises at plan time is recorded in the plan's **Risk** line, with the threat model it needs in the design. An amendment changes the spec only this way:

1. If the spec has no `## Decision log` (it predates the template), add one from
   [`references/spec-template.md`](references/spec-template.md) first, with the decisions the spec already states as
   rows (owner and date as recorded). Then add a row to `## Decision log` for the change. A change to an earlier decision is a new row that names the old one
   under **Supersedes**; the old row stays as it was. Then edit the sections the change touches to match, citing the
   new id, and set the header's status to say the spec is amended and waits for sign-off.
2. Before any review, run `python3 "${CLAUDE_SKILL_DIR}/scripts/check-spec.py" <spec>` (step 11) on the amended spec: fix
   the errors in the sections the amendment touches, and list the others for the owner with step 3's request. Then audit the amendment, not the whole spec: the self-review fork ([`references/self-review.md`](references/self-review.md))
   and then the `auditor` at the class's model ([`references/audit.md`](references/audit.md), "Auditing an amendment")
   check the amended sections and every section that cites a superseded id. For High, run the `risk-assessor` on it before its self-review ([`references/spec-risk.md`](references/spec-risk.md)).
   Log each round as usual, with `--reason "amendment D<n>"`. If the amendment raises the class, follow `audit.md`'s
   "When the class rises to High".
3. Ask the owner to sign off the amended spec, with the new rows and the audit verdict: for High, with a new
   `[SPEC-APPROVED]` on the amended spec. This holds at every class, unlike rule 6's Medium gate, which doesn't wait:
   the owner reviewed the spec before it changed, and an amendment changes what they saw. The owner having decided the
   change isn't the sign-off: what a plan follows is the written amendment. Record the sign-off in the header's status
   (`Amended: D4, signed off by Sam, 2026-12-08`) and in the work item's append-only note. Planning on the amended
   sections waits for it.

## Review and audit gate

Load [`references/self-review.md`](references/self-review.md) after a written spec exists, and [`references/audit.md`](references/audit.md) once the self-review passes.

These are workflow controls: don't put a `## Review and Audit Gate` section in the spec unless an overlay requires it.
