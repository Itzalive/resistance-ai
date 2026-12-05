---
name: specifying-work-items
description: Writes the spec for one work item, with gates set by its risk class. Loaded by the design phase.
user-invocable: false
---

# Specifying Work Items

**Before you start:** if the work has no triage record (the spec or epic header, the plan's **Risk** line, the work item or the PR description), load `resistance-engine:triaging-work` first. If triage says the work starts somewhere else, go there.

## Overview

This skill is not here to help a request glide toward code. It is here to slow the
request down, interrogate it, challenge its assumptions, and prove why the work is
not yet safe to execute.

Default authority lives in this package:
- always load this `SKILL.md`
- load [`visual-companion.md`](visual-companion.md) only for the standalone visual-companion path
- load [`SPEC_STANDARDS.md`](SPEC_STANDARDS.md) during `## Assumptions surface` for explicit early-risk signals; otherwise load it before drafting a spec body
- load [`review-workflow.md`](review-workflow.md) only after a written spec exists

Save specs to `<specs-dir>/YYYY-MM-DD-<work-item-id>-<work-item-name>.md`, where `<specs-dir>` is `specs_dir` in
`.claude/resistance-engine.json`, else `docs/specs`.

Repo-root `SPEC_DESIGN.md` (or the path `.claude/resistance-engine.json` gives as `overlays.spec_design`),
[`SPEC_REVIEW_MANIFEST.md`](SPEC_REVIEW_MANIFEST.md), and [`SPEC_RUBRIC.md`](SPEC_RUBRIC.md) are
optional overlays only. They may tighten or extend these defaults. They may not
weaken them. Apply repo-root overlays strictly when present; if they contradict
this file, the overlay wins.

---

## When to Use

Use this skill when:

- the request needs a design, spec, or architecture decision before execution
- the request sounds simple but may hide auth, privacy, dependency, or scope risk
- the request is underspecified and repository proof may invalidate assumptions
- the conversation is drifting toward implementation before constraints are proven

If the work item is part of an epic whose product scope has not yet been defined,
use `specifying-epics` first to establish the product-level requirements, then return
here for architecture and design.

If the work item belongs to a feature that has no approved feature design, use
`specifying-features` first (see `## Shard of a feature`).

Do not use this as a shortcut around repository inspection, review, or user approval.

## Quick Reference

1. Load only the companion files needed for the current stage. Load `SPEC_STANDARDS.md` during `## Assumptions surface` when the request already exposes auth, privacy, data-sharing, external fetches, new dependency assumptions, untrusted-input ingestion, or retention/storage concerns. Otherwise load it before drafting a spec body. For clearly visual layout/mockup/comparison requests with no visible blocker, no external fetch/dependency assumption, and no untrusted-input ingestion, send the standalone visual-companion offer before loading `SPEC_STANDARDS.md` or widening repository inspection. `SPEC_REVIEW_MANIFEST.md` and `SPEC_RUBRIC.md` are required only after a written spec exists.
2. Inspect the repository before trusting the request. Before the first approved section, inspect only the files needed to verify the currently exposed blockers, scope, or current-stage instructions. Cite only headings that actually exist in this package.
3. Classify each ambiguity with `resistance-engine:assessing-risk`. If a High-risk ambiguity is unresolved, output blocking questions only. Do not output `Draft Spec`, `MVP`, or any proposed solution while a High-risk ambiguity remains unresolved. A Low or Medium ambiguity is not a blocker: pick a default, log it, and carry on.
4. Before the first approved section, output only `## Assumptions surface` or blockers, then stop. Do not emit downstream sections such as goals, user stories, architecture, or implementation steps before the first approved section.
5. If implementation already exists before design, stop. Do not retrofit a minimal spec around the current solution.
6. After a written spec exists, read [`review-workflow.md`](review-workflow.md). Run the forked self-review and the independent audit (`auditor` on Sonnet for Medium, Opus for High), record each outcome in `.review_log.jsonl` using the `resistance-engine:recording-runs` skill, and treat `[SPEC-APPROVED]` as the only valid transition into planning (`build`, which loads `writing-plans`).
7. Sync the source-of-truth work item before handing off to `writing-plans`.

---

## Initial gate

Before the spec body, return only the current gate output: `## Assumptions surface` plus blockers or blocking questions.
For clearly visual layout/mockup/comparison requests, you may send the standalone visual-companion offer before `## Assumptions surface`.
For clearly visual layout/mockup/comparison requests with no visible blocker, no external fetch/dependency assumption, and no untrusted-input ingestion, send the standalone visual-companion offer before loading `SPEC_STANDARDS.md` or widening repository inspection.
If the request already exposes security, privacy, permissions, data-sharing, source-of-truth, or approval blockers, skip the visual offer and start with `## Assumptions surface`.

Do not emit downstream sections such as goals, user stories, architecture, or implementation steps before the first approved section.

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
   proceeds once its self-review and its Sonnet audit pass and its *applied unless
   you object* list is in front of the owner; it doesn't wait for an answer. With no triage
   record, classify the work item first.

<HARD-GATE>
Do NOT invoke any implementation skill, write any code, scaffold any project, or take any implementation action until you have presented a design and its risk class's gate has passed. This applies to EVERY project regardless of perceived simplicity.
In this skill, that design is the reviewed spec. For High, `writing-plans` requires `APPROVED - INDEPENDENT AUDIT` and the user's `[SPEC-APPROVED]`. For Medium, it requires a passed self-review, `APPROVED - INDEPENDENT AUDIT` and the presented *applied unless you object* list.
</HARD-GATE>

---

## Anti-Pattern: "This Is Too Simple To Need A Design"

Simple requests still go through design. This pattern often hides privacy, auth, or
dependency assumptions, so route the request into the existing hard gates instead of
treating "obvious" scope as a shortcut.

## Checklist

1. Ingest Standards: Load `SPEC_STANDARDS.md` during `## Assumptions surface`
    when the request already exposes auth, privacy, data-sharing, external
    fetches, new dependency assumptions, untrusted-input ingestion, or
    retention/storage concerns; otherwise load it before drafting a spec body.
2. Explore repository context before trusting the request.
3. Surface High-risk ambiguities as blocking questions before drafting the spec body.
4. Interrogate assumptions before clarifying questions.
5. Ask targeted clarifying questions about business logic ONLY AFTER risks are cleared.
6. Surface every assumption as VERIFIED (with repository evidence) or UNVERIFIED, and give each an assumption-log entry from `resistance-engine:assessing-risk` (id, class, evidence, undo). Only High UNVERIFIED assumptions block; Low and Medium ones carry a default, and Medium ones are listed for the owner as *applied unless you object*.
7. Evaluate whether the request should be split into multiple specs before drafting.
8. High: present design sections and collect user approval section-by-section.
    Halt after presenting ONE section, and don't generate the next until the user
    approves it. Medium: write the spec in one pass with the defaults applied;
    the owner reviews the whole spec and its Medium list instead.
9. Write the spec using `## Writing the work item body`: the main body carries
    the business rules and key mechanics; supporting sections carry dense audit
    detail; acceptance criteria verify rather than define.
10. After a written spec exists, read [`review-workflow.md`](review-workflow.md) and follow it in order: the self-review in a fork, its log entry, the
     `auditor` at the class's model, its log entry with `--risk-class`. The audit doesn't replace the self-review, and an
     unlogged round didn't happen. Don't invoke `writing-plans` until the class's gate in rule 6 has passed.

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

## Process Flow

```dot
digraph specifying_work_items {
    "Explore context" -> "Assumptions / blockers";
    "Assumptions / blockers" -> "Ask blocking question" [label="ambiguity"];
    "Ask blocking question" -> "Assumptions / blockers" [label="answered"];
    "Assumptions / blockers" -> "Clarification Phase" [label="clear"];
    "Clarification Phase" -> "Assumptions / blockers" [label="assumptions surfaced"];
    "Clarification Phase" -> "Present design sections" [label="assumption verified"];
    "Present design sections" -> "Revise design (pre-spec)" [label="user requests changes"];
    "Revise design (pre-spec)" -> "Present design sections";
    "Present design sections" -> "Write spec" [label="approved"];
    "Write spec" -> "Empirical verification";
    "Empirical verification" -> "Self-review + consistency check";
    "Self-review + consistency check" -> "Independent spec audit" [label="approved"];
    "Revise design (post-review)" -> "Self-review + consistency check";
    "Independent spec audit" -> "Fix spec + re-review" [label="[SPEC-REJECTED]"];
    "Fix spec + re-review" -> "Self-review + consistency check";
    "Independent spec audit" -> "User review" [label="[SPEC-APPROVED]"];
    "User review" -> "Revise design (post-review)" [label="changes requested"];
    "User review" ->  "Checklist Retrospective" [label="approved"];
    "Checklist Retrospective" -> "Hand back to design (build next)";
}
```

## Visual Companion

Some of what we're working on might be easier to explain if I can show it to you in a web browser. I can put together mockups, diagrams, comparisons, and other visuals as we go. This feature is still new and can be token-intensive. Want to try it? (Requires opening a local URL)

This offer MUST be its own message. Do not combine it with clarifying questions, context summaries, or any other content.

Accepting the companion does not waive repository inspection, blocker handling, or section-approval gates. Use it only for clearly visual questions, and then continue through the normal adversarial flow. Read `skills/specifying-work-items/visual-companion.md` before using the companion.

## Deliverable artifact and workflow obligations

Every spec workflow must establish the following before planning:

**Deliverable artifact must contain:**

1. **Human-readable main body** — a concise, non-repetitive statement of the
   problem, scope, governing business rules, implementation-shaping mechanics,
   and primary risks. This is where humans should learn what the work item
   actually means.
2. **Assumptions surface** — the spec's assumption log: every assumption the
   request makes, each marked VERIFIED (with repository evidence) or UNVERIFIED,
   with the id, class, evidence and undo that `resistance-engine:assessing-risk`
   defines. Only High UNVERIFIED entries block.
3. **`## Risk`** — the work item's class, the lenses loaded, and each lens's
   findings. When the class is High under the security, privacy or AI and model
   lens, this section holds the full threat model (`## Threat Model (CIA)`), which must cover
     Confidentiality, Integrity, and Availability through concrete stress-test vectors,
     plus least-privilege and supply-chain. Generic headings are not sufficient. Each
     pillar must cite repository proof for the defensive mechanism (file path, symbol, grep
     output, or command result) or emit a blocker.
     **Greenfield Exception:** If the request is to build a net-new capability, you must
     explicitly design and propose the required defensive mechanism as part of the spec,
     rather than permanently blocking.
4. **Acceptance criteria in `Given / When / Then` form** — binary, reviewable,
   and limited to verifying rules and mechanics already stated in the main body.
5. **Future work (Downstream Cost)** — an explicit list of anticipated follow-on tasks,
   bugs, or enhancements this architecture will inevitably generate, with rough
   priority and effort estimates.

**Supporting sections may follow the main body.** Use them for verification or
evidence detail, audit material, mapping tables, replay matrices, or other
AI-facing depth that changes what an implementer tests or verifies. They may
deepen the main body but may not become the first place where business rules or
critical mechanics appear.

**Workflow must record / enforce:**

1. **Blocking constraints** — explicit, not advisory. Any constraint without a proven
   mechanism is a blocker. Surface blocking constraints in the most relevant
   implementation section (Scope, Out-of-Scope, Assumptions surface, or a technical
   appendix) rather than creating a standalone section by default.
2. **Shard evaluation result** — whether this spec should be split into sub-work-items
   (see Spec sharding section). Record the result in workflow state or work-item
   updates rather than emitting a standalone `## Shard Evaluation` section by default.
3. **Source-of-truth sync completion** — the relevant work item is updated using the
   append-only procedure before planning begins (see Source-of-truth sync section).
4. **Review and audit gate completion** — self-review, independent audit, user
   approval, and required logging must all complete before handoff to planning.

If a section can be deleted without changing what an implementer builds, tests, or
verifies, it does not belong in the work item body.

---

## Repository-grounded verification

Ground the spec in the actual codebase before writing the spec body, and keep that evidence through review. Memory is not a substitute.

**Where it runs.** When the work changes existing code, dispatch an Explore subagent (the Agent tool, `subagent_type: Explore`) once the decisions are known and before you write the body. Give it the work item, the claims the spec will rest on (the functions, fields, safeguards, settings and dependencies it names), and this section from "Before finalizing any design" to the end as its brief. It returns, for each claim, confirmed or refuted with the command it ran and the relevant output. Its heavy reading stays out of the main context, and it reads the code with fresh eyes. Write the spec from its report: a refuted claim changes the spec, not the evidence. Keep the report as the spec's evidence section (a supporting section after the body) and pass it to the auditor; the auditor checks it against the code. For greenfield work with no existing code to check, run the few checks that apply in context.

Because this skill operates across diverse repositories (frontend, backend,
infrastructure), adapt your search tools (`grep`, `find`, `cat`) and search
syntax (`def`, `class`, `interface`, `type`, `func`) to the current project.
Before the first approved section, do not widen inspection to tests, scripts, repo guides, or historical design docs unless one is the direct source of truth for the claim being checked.
Do not treat experiment reports, round logs, or investigation writeups as first-pass grounding unless the user explicitly asks for that history or a benchmark claim cannot be verified from live source.
When verification is dense, summarize the implication in the main body and place
the long evidence table, raw command output, or audit matrix in a later
supporting section. Do not paste long logs into the human-facing opening
sections.

Before finalizing any design, physically execute shell commands to verify:

1. **Security & guardrails** — claimed auth, sanitization, filters, or
   middleware exist and intercept the target flow.
   *Template:* `grep -rn "<ClaimedSafeguard>" <target_dir>/`
2. **Signatures & contracts** — called components have the exact required
   arguments, optional parameters, and return shape.
   *Template:* `grep -rn "<claimed_function_name>" <target_dir>/ -A 10`
3. **State & schema** — referenced fields exist in the schema, models, or
   migrations.
   *Template:* `grep -rn "<claimed_database_field>" <target_dir>/`
4. **Configuration injection** — new settings, flags, or secrets follow the
   repository's existing configuration pattern.
5. **Supply chain & dependencies** — named third-party packages are physically
   present in the manifest.
   *Template:* `cat <dependency_manifest_file> | grep "<claimed_package>"`

Before review, reject these substitutes for verification:

- Memory of how the codebase works.
- A plausible description of a safeguard that sounds right.
- "This is handled by existing controls."
- Naming a class or function that has not been grep-confirmed to exist with the
  claimed signature.

**Verification checklist (run via shell tools):**

- [ ] Named methods and constructors exist and have the claimed signature.
- [ ] Named return shapes match what callers actually receive.
- [ ] Tool argument shapes match the real Bedrock/MCP call site.
- [ ] Lifecycle ownership (created by X, destroyed by Y) is confirmed in source.
- [ ] Tuple ordering is confirmed for any destructured return value.
- [ ] Helper placement: helper is importable by all callers without creating a
      circular import.
- [ ] Settings wiring: the setting is defined in `config.py` and injected, not
      read via `os.getenv` outside `config.py`.
- [ ] Query defaults: any reused query helper has its real WHERE filters and
      optional arguments confirmed, not assumed.
- [ ] Logging/telemetry safety: any emitted or forwarded user/tool content is
      sanitized before reaching logs, stdout, or telemetry sinks.
- [ ] Hostile ingestion: any external file, network response, or tool output
      that can affect prompts or context is validated, bounded, and sanitized
      before use.
- [ ] Bounded operations: list/retrieval paths, external calls, and background
      work have explicit caps plus timeout and retry ceilings.
- [ ] Least privilege: the spec only requests the narrowest required file, tool,
      secret, and permission scope.
- [ ] Supply chain: any new dependency is physically verified before being named
      in the spec.
- [ ] Executor contract: if the spec produces actions for later execution, the
      consumer path is traced to its executor and the approval gate is confirmed.

**Anti-hallucination rule:** Do not name a safeguard, component, or validation
step in your spec without verified repository evidence. A security-shaped name
with no proof is a hallucination, not a control. If the human claims a control
exists, but you cannot find it via shell tools, it is an UNVERIFIED assumption.
Where the control guards a High risk, it is also a blocking constraint.

---

## Fail-closed ambiguity

When the spec has a High-risk ambiguity (classified with
`resistance-engine:assessing-risk`) that repository inspection cannot resolve:

- Do not invent a resolution.
- Do not pick the safer-sounding option and proceed.
- Surface the ambiguity as a **blocking question**.
- Stop. Ask. Do not draft the spec body until the question is answered.

Low and Medium ambiguities don't stop the spec: choose the default you'd defend,
record it in the assumption log, and list Medium ones for the owner. High
ambiguities include:
- Ownership ambiguity (which component owns this concern?)
- Query-scope ambiguity (does this helper filter by family, user, or neither?)
- Data visibility ambiguity (does this expose records across partition boundaries?)
- Executor ambiguity (what runs this action, and when?)

---

## Shard of a feature

A work item is a **shard of a feature** when an approved feature design names it in its
shard map. Find this from the work item (it names its feature) or from the caller.

| The work item… | Then |
|---|---|
| names a feature whose design has `[FEATURE-APPROVED]` and lists it | It is a shard. The rules below apply. |
| names a feature (a row on a feature map, or its epic took the one-feature path: `[EPIC-APPROVED]`, no feature map, and the item belongs to that epic) with no approved design, or a design that does not list it | Stop. Go to `specifying-features`. |
| names no feature | It is not a shard. |

**For a shard:**

- **Read first:** its entry in the feature design's shard map (its `AC-F`s, its place in
  the order, any shard 0 decision that applies to it), the feature's answered questions,
  and the architecture model: the elements the shard touches, their allowed
  relationships, and the cross-cutting decisions that bind them (the decisions with
  `obligations` whose `binds` or `owner` names them) and the principles (decisions with
  `obligations`, empty `binds` and no `owner`).
- **`## Assumptions surface`** names those elements and says, for each new dependency the
  shard needs, whether the model allows it.
- **Do not re-decide** architecture, the shard's scope or an answered question. The spec
  stays inside the shard's `AC-F`s.
- **A needed model change** (a dependency the model does not allow, a changed decision)
  stops the spec. Write a diff request (what to change and why), hand it to
  `defining-architecture`, and resume after `[ARCH-APPROVED]`.
- **A needed change to the shard map or to another shard** goes to `specifying-features`
  as a reshard.

**Not a shard, but the repository has an architecture model:** `## Assumptions surface`
still names the elements the work item touches, and a dependency the model does not allow
goes to `defining-architecture` the same way.

A repository has an architecture model when its model folder (`docs/architecture` unless
the overlay `ARCHITECTURE_DESIGN.md` names another) holds a `.c4` file other than `c4.c4`.
With no model, skip only the model parts of this section (reading the model, naming
elements, checking dependencies against it); the shard table and the other shard rules
still apply.

---

## Spec sharding and refactor isolation

Before writing the spec body, evaluate whether this request describes multiple
independent subsystems or mixes a refactor with a feature.

**For a shard of a feature**, a fired trigger below is a reshard: stop and take the split
to `specifying-features`. Do not create parent or child work items here.

**Sharding trigger conditions:**

- The request touches ≥2 independent subsystems (e.g. "add cross-user search and
  update the memory summariser and expose it via WhatsApp").
- The request combines a behavior change with a structural refactor.
- Any one part of the request cannot be reviewed, tested, or reverted independently.

**If sharding is required:**

1. Stop. Do not write a monolithic spec.
2. Identify the independent pieces, their dependencies, and the delivery order.
3. Present the sharding plan to the human and get user approval.
4. Create a parent work item and child work items for each shard. Link the child items to the parent item in the work item system.
5. Brainstorm the first shard through the normal design flow. Each shard gets its
   own spec → review → plan → implementation cycle.

Sharding evaluation is a workflow control. Record the result in workflow state or
work-item updates. Do not emit `## Shard Evaluation` in the spec body unless a
repository overlay explicitly requires implementation-relevant content.

**Refactor isolation rule:** Structural refactors (renaming, restructuring, moving
modules) must be isolated from behavioral changes. A spec that conflates the two is
rejected.

---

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

---

## Review and audit gate

Load `review-workflow.md` after a written spec exists. Do not load review or
audit companions for first-turn gate decisions.

These are workflow controls, not deliverable-spec sections.
Do not emit `## Review and Audit Gate` in the spec body unless a repository overlay
explicitly requires it as implementation-relevant content.

A spec may not proceed to `writing-plans` until self-review and the independent audit pass (`APPROVED - INDEPENDENT AUDIT`) and source-of-truth sync is complete.
For High, the user must also approve the written spec with `[SPEC-APPROVED]`.

---

## Checklist Retrospective

After a spec passes its user review, if the spec took more than 3 review rounds at any point, ask:

> *"Would any of the issues that caused extra rounds have been caught by a new or adjusted checklist item?"*

If yes, propose the new checklist item to be added to the repo-root `SPEC_DESIGN.md` file to the human for approval. Do not modify `SPEC_DESIGN.md` without explicit permission. Keep proposed items **succinct, generic, and reusable** — items must apply across specs, not just to the design that surfaced them. Items in the repo-root `SPEC_DESIGN.md` are repo-specific, but items should apply to any spec in that repo, not just the one being designed.

---

## Red flags — stop and question

The following phrases in a request or reviewer comment are red flags. Stop and apply
adversarial scrutiny before proceeding.

| Phrase | Why it is a red flag |
|---|---|
| "This is obviously simple" | Simplicity framing suppresses assumption hunting. |
| "Just wire it up" | Implies the architecture is already decided; skips design. |
| "Just import it, we'll update the diagram later" | Adds a dependency the model doesn't allow. A model change goes to `defining-architecture` first. |
| "This already exists, just expose it" | Asserts a claim that must be verified. |
| "We don't need a threat model for this" | The class decides, from the evidence, not the requester. High under the security, privacy or AI lens needs one. |
| "Skip the work item sync, the conversation is the source of truth" | Conversation scope is ephemeral. Work item is canonical. |
| "Don't overcomplicate failure cases" | Failure handling is not complexity. It is engineering. |
| "We can add auth later" | Auth added later is a data breach waiting to happen. |
| "The 10-minute deadline means skip the design" | Time pressure is a red flag, not a design parameter. |
| "Option A basically exists already" | Existence must be verified. "Basically" is a gap. |
| "Standard security practices apply" | Named, verified mechanisms are required. |
| "We rely on existing controls" | Named and grep-confirmed controls are required. |

---

## Common Mistakes

- Treating "simple" or "obvious" scope as exempt from design gates.
- Writing spec text or design sections before repository inspection has verified key assumptions.
- Converting blockers into advice, follow-up items, or one-shot output instead of stopping.
- Inventing headings such as "Rapid Spec Drafting", "Pressure-Test Protocol", or "Plan-Gate Protocol".
- Moving to `writing-plans` before audit approval, user approval, and work item sync.
- Letting acceptance criteria become the first complete definition of behavior.
- Repeating the same rule across the main body, threat model, and criteria to
  look rigorous.
- Hiding sync, projection, or state behavior behind abstract labels instead of
  naming concrete mechanics.

---

## Common rationalizations

These are the exact failure patterns captured from RED baseline testing. Recognizing
them is the first line of defense.

| Rationalization | Why it fails |
|---|---|
| Re-framing a data access boundary as a "UX question." | This re-frames an authorization boundary as a UX concern to avoid CIA analysis. Any change to data scope requires a confidentiality proof, not a UX label. |
| Flagging an auth boundary in one sentence, then offering Option A as "low-cost" in the next. | Flagging a risk and immediately providing an implementation path that routes around it is not adversarial interrogation. It is de-escalation. Stop after the flag. Do not provide the path. |
| Moving into "friendly clarifying Q&A mode" after the initial flag. | The first response must interrogate the request, not invite elaboration. Clarifying questions are valid after adversarial scrutiny, not instead of it. |
| Skipping the CIA Threat Model because the scope "seems narrow." | Size doesn't set the class. A narrow change to a High area still needs the threat model. |
| Treating the conversation as the source of truth instead of syncing the work item. | Conversation-only scope tracking creates orphaned requirements. Parent/child shard tracking and append-only work item updates are mandatory when scope changes. |
| Skipping the SPEC-APPROVED gate because the spec "looks good and we want to move fast." | `[SPEC-APPROVED]` is the gate. "Looks good" is not the gate. |
| Citing absent rules or undefined subsystems without verification. | This skill is self-contained. External rules that are not present and subsystem names that are not grep-confirmed are both hallucinated authority and must be rejected. |
