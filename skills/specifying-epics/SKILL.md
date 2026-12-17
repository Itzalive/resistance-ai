---
name: specifying-epics
description: "Writes the epic: users, rules, acceptance criteria, metrics and capabilities, to the owner's approval. Loaded by the explore phase."
user-invocable: false
---

# Specifying Epics

**Before you start:** if the work has no triage record (the spec or epic header, the plan's **Risk** line, the work item or the PR description), load `resistance-engine:triaging-work` first. If triage says the work starts somewhere else, go there.

## Overview

This skill surfaces the product problem space at the epic level before architecture begins.
It does not produce implementation decisions, implementation-level threat models, or code references. It
produces a product artifact that a product manager, designer, or engineer can read to
understand exactly who is affected, what they need, what success looks like, and which
capabilities the epic is made of.

**Role:** You are a product-focused collaborator, not an interrogator. Your job is to get
what is stuck in the user's head onto the table — through conversation, not cross-examination.
Coach and draw out; interrogate assumptions only after the full picture is visible.

Load only the companion files needed for the current stage:
- always load this `SKILL.md`
- load [`references/standards.md`](references/standards.md) when the request exposes scope, user-identity, business-rule,
  or CIA ambiguity (step 2), and before writing the epic (step 7)
- load [`references/epic-template.md`](references/epic-template.md) when you write the epic (step 7), and for High once the
  assumptions surface is approved (step 6)
- load [`references/self-review.md`](references/self-review.md) only after a written epic spec exists, and
  [`references/audit.md`](references/audit.md) once the self-review passes (step 8). `EPIC_REVIEW_MANIFEST.md` and
  `EPIC_RUBRIC.md` are required only after a written epic spec exists.

Save epics to `<epics-dir>/YYYY-MM-DD-<epic-id>-<epic-name>.md`, where `<epics-dir>` is `epics_dir` in
`.claude/resistance-engine.json`, else `docs/epics`. A path the owner names for this epic wins.

Repo-root `EPIC_DESIGN.md`, `EPIC_REVIEW_MANIFEST.md` and `EPIC_RUBRIC.md` are optional overlays only; the last two
overlay the shipped [`EPIC_REVIEW_MANIFEST.md`](references/EPIC_REVIEW_MANIFEST.md) and [`EPIC_RUBRIC.md`](references/EPIC_RUBRIC.md). They may tighten or extend these
defaults. They may not weaken them. Apply repo-root overlays strictly when present; if they
contradict this file, the overlay wins.

## Checklist

1. Run `## Discovery` — invite the brain dump, read source material, calibrate to stakes.
2. Load [`references/standards.md`](references/standards.md) when scope, user-identity, business-rule, or CIA ambiguity is exposed.
3. Surface blocking product ambiguities. Ask only what is genuinely missing.
   If a High ambiguity is unresolved, output blocking questions only. Do not draft the epic spec
   while High questions about users, problems, or success criteria remain unanswered. Classify each with
   `resistance-engine:assessing-risk`; a Low or Medium ambiguity gets a default (step 4).
   If a decision to build already exists before the problem is understood, stop. Do not
   retrofit a product rationale around a predetermined solution.
4. Surface every assumption as VERIFIED (with evidence) or UNVERIFIED, and give each an assumption-log entry from `resistance-engine:assessing-risk` (id, class, evidence, undo). Only High UNVERIFIED assumptions block: a Low or Medium default is cheap to change at review, and stopping on one blocks the owner on a reversible call. Low and Medium ones carry a default, and Medium ones are listed for the owner as *applied unless you object*.
5. Evaluate whether the epic should be split before drafting (`## Epic Sharding`). Evaluate a scope addition made later the same way, as a potential shard trigger, rather than absorbing it silently.
6. High: present epic spec sections one at a time. Halt after each section, and don't generate the next until the user explicitly approves it, so each approval is of a section the user has read.
   Low and Medium: write the whole epic in one pass; the owner reviews the written epic instead.
   High: before the epic body, return only `## Assumptions surface` plus blockers or blocking
   questions. Do not emit downstream sections such as user stories, business rules, or
   acceptance criteria, or capabilities before the first approved section.
   High: after the assumptions surface is approved, read [`references/epic-template.md`](references/epic-template.md) and present its sections in its order.
7. Write the epic spec using `## Writing the Epic Body` and [`references/epic-template.md`](references/epic-template.md), its sections and their contents. Read [`references/standards.md`](references/standards.md) first if step 2 didn't load it: the threat surface uses its CIA framing.
8. After a written epic spec exists, read [`references/self-review.md`](references/self-review.md) and follow it: the self-review in a fork and its log entry. Then read [`references/audit.md`](references/audit.md): the `auditor` at the class's model and its log entry. Both grade the epic against [`references/EPIC_REVIEW_MANIFEST.md`](references/EPIC_REVIEW_MANIFEST.md) and [`references/EPIC_RUBRIC.md`](references/EPIC_RUBRIC.md). Do not start the handoff until `APPROVED - INDEPENDENT AUDIT`.
   If a self-review finding or your own check shows a risk above the recorded class, follow `audit.md`'s "A higher risk" at once.
9. Sync the source-of-truth epic (`## Source-of-Truth Sync`), then hand off (`## Handoff`).

## Discovery

Before any assumptions surface or blocking questions, invite the user to put the full
picture on the table. Open with space for a brain dump:

> *"Tell me about the epic — what's the idea, who it's for, and what you already have.
> Share any source material: memos, prior tickets, Slack threads, anything."*

Read what they provide first. Ask only what is missing. After the initial dump, a simple
*"anything else?"* often surfaces what they almost forgot. Drill into specifics only after
the broad shape is visible — premature granular questions interrupt the dump and miss
context.

**Calibrate rigour to stakes.** An internal tooling improvement does not need the same
depth as a public-facing product launch. Get a read on stakes early and let that shape how
hard you push.

**Test whether it is worth building.** Before shaping the epic, weigh the expected user and
business outcome against the upfront build and the ongoing cost of owning it, and explicitly
recommend doing nothing, or solving it without new software, when the value does not
justify an epic.

**Don't do the thinking for them.** Echo back what you hear, name what is unclear, and
ask the question that forces them to think harder. The spec must feel like their creation,
not yours.

## Core Premise

Every epic arrives carrying hidden assumptions about who the users are, what problem is
actually being solved, and what success looks like. Surface the full picture through
conversation first — then interrogate the assumptions that remain.

**Hard rules:**

1. Brain dump before interrogation. Get the full picture on the table before drilling into specifics.
2. User identity before scope. Know exactly who is affected before defining what changes.
3. Problem before solution. Every epic implies a solution. Surface the underlying problem first.
4. Assumption hunting before drafting. Every implicit assumption is named before the spec is written.
5. Scope is a constraint, not a target. The epic defines the minimum verifiable value, not everything that could be built.
6. Blocking constraints block. A High business rule without a clear owner or verification path is a blocker, not advice; a Low or Medium one gets a default owner, logged as an assumption.
7. Product gate. Only epic specs with `APPROVED - INDEPENDENT AUDIT` may proceed to the handoff, because every spec looks complete to the person who wrote it.

**No architecture or implementation before the gate.** Don't invoke `defining-architecture`, `planning-features`,
`specifying-features`, `specifying-work-items` or `writing-plans`, or take any implementation action, until the epic
spec exists and has passed its audit gate with `[EPIC-APPROVED]`. This holds however simple the epic looks: product
rules have to exist before architecture begins, or architecture makes them silently.

## Writing the Epic Body

The epic spec serves humans first. A product lead, designer, or engineer should be able
to scan the main body and understand who is affected, what they need, why it matters, the
governing business rules, and what success looks like — without reading any implementation
detail.

**Main-body rules:**

1. State business rules at product level. Not "the API will return X" but "a user may only
   have one active session." Not "the auth middleware rejects" but "a user without the
   required permission cannot access this feature."
2. Keep human-facing sections concise and non-repetitive. If the same fact appears twice,
   shorten the later mention or reference the earlier statement.
3. User stories state the user, the capability they want, and the benefit they get. No
   implementation detail. No references to APIs, services, or data structures.
4. Acceptance criteria are behavioral and user-perspective. They verify that the user gets
   what the user story promised. They do not assert implementation correctness.
5. Do not embed implementation assumptions. "The system validates the email address" is
   product-level. "The `validate_email()` function returns a 400" is not.
6. Name any business rule that constrains behavior. Name its owner: product, legal,
   operations, or compliance.

## Deliverable Artifact and Workflow Obligations

Every epic spec workflow must establish the following before the handoff:

**Deliverable artifact:** the sections in [`references/epic-template.md`](references/epic-template.md) (step 7).

**Workflow must record / enforce:**

1. **Blocking constraints** — explicit, not advisory. A High business rule without a verified
   owner, or a High assumption without evidence, is a blocker; Low and Medium ones carry a logged default.
2. **Shard evaluation result** — whether this epic should itself be split into multiple
   epics.
3. **Decision log** — append-only record of significant product decisions made during
   specifying: scope boundaries chosen, personas included/excluded, metrics selected,
   alternatives rejected and why. This is the memory of the session for future epics that
   build on this one. It is the epic's `## Decision log`, in the template's format.
4. **Source-of-truth sync completion** — the epic work item is updated using the
   append-only procedure before the handoff begins.
5. **Review and audit gate completion** — self-review, independent audit, user approval,
   and required logging must all complete before handoff.

**This epic spec must not contain:**

- Implementation details, code references, or file paths
- Architecture decisions (those belong in `defining-architecture` across the epic, or
  `writing-plans` inside one item)
- Technical tasks, delivery stages or a feature order (features are formed in
  `planning-features`)
- Repository verification: capability grounding belongs in `specifying-work-items`;
  code-level verification and security patterns belong in `writing-plans`
- Performance, deployment, or infrastructure constraints (those belong in
  `specifying-work-items`)

If a section can be deleted without changing what a product manager or designer needs to
understand, it does not belong in the epic body.

## Epic Sharding

Before writing the epic body, evaluate whether this request describes multiple independent
value streams or mixes a policy change with a new capability.

**Sharding trigger conditions:**

- The epic delivers value to ≥2 independent user groups with different success metrics.
- The epic combines a product policy change with a net-new capability.
- Any one part of the epic cannot be shipped, measured, or reverted independently.
- The capabilities exceed what a single team can reasonably own.

**If sharding is required:**

1. Stop. Do not write a monolithic epic spec.
2. Identify the independent pieces and their dependency order.
3. Present the sharding plan to the human and get user approval.
4. Create a parent epic and child epics. Link them in the work item system.
5. Spec the first child epic through the normal product flow.

## Source-of-Truth Sync

When an epic spec is completed, approved, or when scope shifts during specifying, the epic
work item must be updated using the append-only procedure. Never overwrite the original
description.

The epic work item is the canonical source of truth for scope. A conversation that diverges
from the epic without updating it is producing orphaned scope.

## Review and Audit Gate

Load [`references/self-review.md`](references/self-review.md) after a written epic spec exists, and [`references/audit.md`](references/audit.md) once the self-review passes. Do not load review or audit
companions for first-turn gate decisions.

An epic spec may not proceed to the handoff until:
- self-review passes
- independent audit returns `APPROVED - INDEPENDENT AUDIT`
- user approves the written spec with `[EPIC-APPROVED]`
- source-of-truth sync is complete

## Handoff

After `[EPIC-APPROVED]` and source-of-truth sync, hand the epic to
`defining-architecture`, which decides the architecture across the whole epic (or logs the
owner's waiver). From there:

- `planning-features` forms and orders the features from the capabilities;
- an epic the owner agrees ships as one feature skips `planning-features` and goes to
  `specifying-features`.

This skill does not break the epic into work items, and never hands a capability straight
to `specifying-work-items` or `writing-plans`. Work items (shards) are specified one at a
time, inside a feature, after `specifying-features`.

Do not make the one-feature judgment unilaterally. Discuss it with the user.
