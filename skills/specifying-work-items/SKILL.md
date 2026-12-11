---
name: specifying-work-items
description: Writes the spec for one work item, with gates set by its risk class. Loaded by the design phase.
user-invocable: false
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/check-spec.py" *)
---

# Specifying Work Items

**Before you start:** if the work has no triage record (the spec or epic header, the plan's **Risk** line, the work item or the PR description), load `resistance-engine:triaging-work` first. If triage says the work starts somewhere else, go there.

## Overview

This skill is not here to help a request glide toward code. It is here to slow the
request down, interrogate it, challenge its assumptions, and prove why the work is
not yet safe to execute.

Load only the companion files needed for the current stage:
- always load this `SKILL.md`
- load [`references/visual.md`](references/visual.md) only for the standalone visual-companion path (step 1)
- load [`references/standards.md`](references/standards.md) during `## Assumptions surface` for explicit early-risk signals; otherwise load it before drafting a spec body
- load [`references/shards.md`](references/shards.md) when the work item names a feature, the repository has an architecture model, or the request may need splitting (steps 3 and 8)
- load [`references/grounding.md`](references/grounding.md) before the spec body; its Explore subagent runs when the work changes existing code (step 10)
- load [`references/spec-template.md`](references/spec-template.md) when you write the spec (step 10), and for High once the assumptions surface is approved (step 9)
- load [`references/self-review.md`](references/self-review.md) only after a written spec exists, and [`references/audit.md`](references/audit.md) once the self-review passes (step 11). `SPEC_REVIEW_MANIFEST.md` and `SPEC_RUBRIC.md` are required only after a written spec exists.

Inventing headings such as "Rapid Spec Drafting", "Pressure-Test Protocol", or "Plan-Gate Protocol" is a common mistake.

Save specs to `<specs-dir>/YYYY-MM-DD-<work-item-id>-<work-item-name>.md`, where `<specs-dir>` is `specs_dir` in
`.claude/resistance-engine.json`, else `docs/specs`.

Repo-root `SPEC_DESIGN.md` (or the path `.claude/resistance-engine.json` gives as `overlays.spec_design`),
[`SPEC_REVIEW_MANIFEST.md`](references/SPEC_REVIEW_MANIFEST.md), and [`SPEC_RUBRIC.md`](references/SPEC_RUBRIC.md) are
optional overlays only. They may tighten or extend these defaults. They may not
weaken them. Apply repo-root overlays strictly when present; if they contradict
this file, the overlay wins.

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
    If the work item names a feature, or the repository has an architecture model (its model folder, `docs/architecture` unless the overlay `ARCHITECTURE_DESIGN.md` names another, holds a `.c4` file other than `c4.c4`), load [`references/shards.md`](references/shards.md) now: a feature with no approved design that lists this item stops the spec and goes to `specifying-features`.
4. Surface High-risk ambiguities as blocking questions before drafting the spec body. Where an existing control with no test answers one, offer a preparatory test with them (`resistance-engine:assessing-risk`, closed risks).
5. Interrogate assumptions before clarifying questions.
6. Ask targeted clarifying questions about business logic only after risks are cleared, so the answers aren't spent on a design the risks would change.
7. Surface every assumption as VERIFIED (with repository evidence) or UNVERIFIED, and give each an assumption-log entry from `resistance-engine:assessing-risk` (id, class, evidence, undo). Only High UNVERIFIED assumptions block; Low and Medium ones carry a default, and Medium ones are listed for the owner as *applied unless you object*.
8. Evaluate whether the request should be split into multiple specs before drafting: load [`references/shards.md`](references/shards.md) for the sharding triggers and refactor isolation when the request touches two or more subsystems, mixes a refactor with a behaviour change, or has a part that can't be reviewed, tested or reverted on its own.
9. High: present design sections and collect user approval section-by-section.
    Halt after presenting one section, and don't generate the next until the user
    approves it, so each approval is of a section the user has read.
    High: before the first approved section, output only `## Assumptions surface` or blockers, then stop. Do not emit downstream sections such as goals, user stories, architecture, or implementation steps before the first approved section.
    High: after the assumptions surface is approved, read [`references/spec-template.md`](references/spec-template.md) and present its remaining sections in its order.
    Medium: write the spec in one pass with the defaults applied, with no first-reply stop and no section approvals;
    the owner reviews the whole spec and its Medium list instead.
10. Write the spec using `## Writing the work item body` and [`references/spec-template.md`](references/spec-template.md), its sections and their contents: the main body carries
    the business rules and key mechanics; supporting sections carry dense audit
    detail; acceptance criteria verify rather than define. Before the body, load [`references/grounding.md`](references/grounding.md): when the work changes existing code, dispatch its Explore subagent once the decisions are known and write the body from its report; for greenfield work, run the checks that apply in context.
11. After a written spec exists, run `python3 "${CLAUDE_SKILL_DIR}/scripts/check-spec.py" <spec>`, with `--require "<heading>"` for each section the overlay adds, and fix every error it reports before the fork (its advice is optional). For High, dispatch the `resistance-engine:risk-assessor` agent (`model`: `opus`, or `reviewer_models` in `.claude/resistance-engine.json`; [`references/spec-risk.md`](references/spec-risk.md)). Then read [`references/self-review.md`](references/self-review.md) and follow it: the self-review in a fork and its log entry. Then read [`references/audit.md`](references/audit.md): the
     `auditor` at the class's model, its log entry with `--risk-class`. The audit doesn't replace the self-review, and an
     unlogged round didn't happen. Don't invoke `writing-plans` until the class's gate in rule 6 has passed.
     If a self-review or audit finding, or your own check, raises the class to High, follow `audit.md`'s "When the class rises to High" at once, even mid self-review.

## Core Premise

Every request is guilty until proven innocent: repository evidence must prove its
scope, safety, and any supposedly "simple" framing before design begins. Otherwise
assume hidden privacy, auth, or dependency risk.

**Hard rules:**

1. Internal skepticism, external partnership. Internally interrogate structural and
   security risk before business logic; externally surface blockers as surgical,
   consultative questions. Move to feature clarification only after those blockers
   are cleared.
2. Assumption hunting before architecture. Every implicit assumption is named and
   stress-tested before any design is proposed.
3. Burden of proof on the requester. A claim about safety, existence, or low
   risk counts only with repository evidence. Without it, the claim is an
   UNVERIFIED assumption, classified by `resistance-engine:assessing-risk`:
   High blocks; Low and Medium go in the assumption log with a default.
4. Blocking constraints block. A High-risk constraint without a proven
   mechanism is a blocker, not advice.
5. No de-escalation of High risk. Once you raise a High risk, stop; do not
   offer an implementation path around it. Low and Medium calls are decided,
   not escalated: the owner is asked only about what a revert can't undo.
6. Planning gate, by the risk class recorded at triage
   (`resistance-engine:triaging-work`). A High spec proceeds to `writing-plans`
   only with `APPROVED - INDEPENDENT AUDIT` and `[SPEC-APPROVED]`. A Medium spec
   proceeds once its self-review and its audit (on the model
   `resistance-engine:triaging-work`'s "Reviewer models" names) pass and its
   *applied unless you object* list is in front of the owner; it doesn't wait for
   an answer. With no triage record, classify the work item first.

**No implementation before the gate.** Don't invoke any implementation skill, write any code, scaffold any project, or take any implementation action until you have presented a design and its risk class's gate has passed. This applies to every project, however simple it looks: simple-looking requests are where hidden auth, privacy and dependency assumptions get through.
In this skill, that design is the reviewed spec. For High, `writing-plans` requires `APPROVED - INDEPENDENT AUDIT` and the user's `[SPEC-APPROVED]`. For Medium, it requires a passed self-review, `APPROVED - INDEPENDENT AUDIT` and the presented *applied unless you object* list.
The one exception is a test-only preparatory change the owner accepts (`resistance-engine:assessing-risk`, closed risks).

## Writing the work item body

The written work item serves humans first. A product lead, engineer, or reviewer
should be able to scan the main body and understand what changes, why it changes,
the governing business rules, the key mechanics, and the primary risks before
reading any deep audit detail.

**Main-body rules:**

1. Put the actual business rules and implementation-shaping mechanics in the main
   body. Acceptance criteria and supporting sections may verify or deepen them,
   but they may not define critical behavior for the first time.
2. Keep human-facing sections concise and non-repetitive. If the same fact
   appears twice, shorten the later mention or reference the earlier statement
   instead of restating the full prose.
3. Supporting sections come later and exist for dense verification, evidence,
   audit notes, mapping tables, or similar AI-facing detail. Keep those sections
   flexible; do not freeze one exact appendix list forever.
4. Avoid abstract system words unless you unpack them immediately with concrete
   meaning. For synchronization, projection, event-driven, or state-driven
   work, the main body must name the source, target, trigger, mapping, state
   rules, and replay / retry / failure behavior, plus ordering or idempotency
   when those affect correctness.
5. Lead with the trigger. The opening lines name what causes this work item's
   behavior to start; if it takes over from another step, say so plainly before
   deeper mechanics.
6. State ownership early. Say what this work item is responsible for and
   separate it from what upstream or downstream work items own. Where an
   adjacent work item owns ingestion, lookup, forwarding, or confirmation,
   say so in Out of Scope instead of leaving the boundary to inference.
7. Describe the runtime path, not backlog history. Related work items may be
   cited for traceability, but behavior is stated in runtime terms: what is
   consumed, looked up, changed, emitted, and when nothing happens. Acceptance
   criteria follow suit ("Given message X is received", "Given record Y is in
   state Z"), not project sequencing.
8. First-read test: a developer who reads the opening once should know why the
   work exists, what wakes it up, what it checks, what it changes, and what it
   emits. Cut scenario detail that does not change what is built or verified.

## Deliverable artifact and workflow obligations

Every spec workflow must establish the following before planning:

**Deliverable artifact:** the sections in [`references/spec-template.md`](references/spec-template.md) (step 10), ending with its `## Decision log`.

**Workflow must record / enforce:**

1. **Blocking constraints** — explicit, not advisory. A High constraint without a proven
   mechanism is a blocker (Core Premise rule 4); a Low or Medium one carries a logged default. Surface blocking constraints in the most relevant
   implementation section (Scope, Out-of-Scope, Assumptions surface, or a technical
   appendix) rather than creating a standalone section by default.
2. **Shard evaluation result** — whether this spec should be split into sub-work-items
   (see [`references/shards.md`](references/shards.md)). Record the result in workflow state or work-item
   updates rather than emitting a standalone `## Shard Evaluation` section by default.
3. **Source-of-truth sync completion** — the relevant work item is updated using the
   append-only procedure before planning begins (see Source-of-truth sync section).
4. **Decision log** — every owner decision, and every default that changes a gate or threshold, is a row in the
   spec's `## Decision log`, in the template's format, so plans, issues and logs cite its id instead of restating it.
5. **Review and audit gate completion** — self-review, independent audit, the
   class's approval (rule 6), and required logging must all complete before handoff to planning.

If a section can be deleted without changing what an implementer builds, tests, or
verifies, it does not belong in the work item body.

## Fail-closed ambiguity

When the spec has a High-risk ambiguity (classified with
`resistance-engine:assessing-risk`) that repository inspection cannot resolve:

- Do not invent a resolution.
- Do not pick the safer-sounding option and proceed.
- Surface the ambiguity as a **blocking question**.
- Stop. Ask. Do not draft the spec body until the question is answered.
- Do not output `Draft Spec`, `MVP`, or any proposed solution while a High-risk ambiguity remains unresolved. A Low or Medium ambiguity is not a blocker: pick a default, log it, and carry on.

Low and Medium ambiguities don't stop the spec: choose the default you'd defend,
record it in the assumption log, and list Medium ones for the owner. High
ambiguities include:
- Ownership ambiguity (which component owns this concern?)
- Query-scope ambiguity (does this helper filter by family, user, or neither?)
- Data visibility ambiguity (does this expose records across partition boundaries?)
- Executor ambiguity (what runs this action, and when?)

## Source-of-truth sync

When a spec is completed, approved, or when scope shifts during specifying work items, the
work item must be updated using the append-only procedure. Never overwrite the original
description.

These are workflow controls, not deliverable-spec sections.
Do not emit `## Source-of-Truth Sync` in the spec body unless a repository overlay
explicitly requires it as implementation-relevant content.

The work item is the canonical source of truth for scope. A conversation that diverges
from the work item without updating the work item is producing orphaned scope. This includes
any discovery during specifying work items that changes the blast radius, the subsystems
affected, or the acceptance criteria.

## Amending an approved spec

A spec is approved once its class's gate has passed (rule 6). After that, a change to its rules, decisions,
acceptance criteria or risk is an amendment, whoever raises it: the owner, a High open decision from `writing-plans`
or from an executor's spec hole, or code review. A Low or Medium gap found while planning stays in the plan's
`## Assumptions`, as `writing-plans` says. An amendment changes the spec only this way, so the plan, the audit and the owner
all keep reading one spec:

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
