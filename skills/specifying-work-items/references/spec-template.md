# Spec template

Load this file at step 10, when you write the spec body, and for High at step 9, once the assumptions surface is
approved. The spec uses these sections, in this order; the text under each heading says what the section holds. A
section's guidance is not copied into the spec.

Contents: Header · 1. Main body · 2. Assumptions surface · 3. Risk · 4. Acceptance criteria · 5. Must not change ·
6. Future work · Supporting sections · Decision log

## Header

The spec's title, then the triage line from `resistance-engine:triaging-work` (class and lenses loaded) and its status.
After an amendment, the status names it and its sign-off (SKILL.md, "Amending an approved spec").
A Medium spec's status line starts `**Status:** `APPROVED - INDEPENDENT AUDIT`` once its gate passes, and a High spec's starts `**Status:** `[SPEC-APPROVED]``. Code review takes the first commit that adds that line as the spec's baseline for Closed risks (`resistance-engine:assessing-risk`, closed risks); a spec that was ever High uses the `[SPEC-APPROVED]` line.
A spec that was ever High and is moved to Medium still ends with the owner's `[SPEC-APPROVED]` after its audit, and its status line starts `**Status:** `[SPEC-APPROVED]``, not the Medium marker.

## The sections

1. **Human-readable main body** — a concise, non-repetitive statement of the
   problem, scope, governing business rules, implementation-shaping mechanics,
   and primary risks. This is where humans should learn what the work item
   actually means. A rule that applies an owner's decision cites its decision id (`D2`) from the decision log.
   A trust rule (how untrusted text is handled: escaped, quoted as data, length-capped, parsed safely) names every
   place it applies: each place that reads untrusted text into a model prompt, each place that writes into a block a
   model reads, each parser of that text, and each other place that interprets it (a query, a shell, a template, a
   file path). A rule stated once for "all input" leaves the plan writer to find the places, and the one it misses is
   the hole.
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

     For High, and for any spec that counts a risk Closed by a control already in the code, this section holds the
     risk register as a table (`resistance-engine:assessing-risk`'s fields, `R` ids): at High, the `risk-assessor`'s
     from step 11; otherwise written inline.
4. **Acceptance criteria in `Given / When / Then` form** — binary, reviewable,
   and limited to verifying rules and mechanics already stated in the main body.
5. **`## Must not change`** — what the work item's code does today and must still do after the change: `MNC1`…`n`,
   in the acceptance criteria's `Given / When / Then` form, one current behaviour each, with concrete values (the
   users, records and fields a test would use). Pick the behaviours a careless change would break: the default path the
   change sits beside, the callers it shares a function with, the access rules it must keep. Each becomes a test that
   passes on today's code before anything changes (`writing-plans`), so a wrong description of today's code shows up
   before the change, not after it. Required for Medium and High; work with no existing code to keep writes "None".
   A risk counted Closed by a control already in the code gets a row here too, naming the test file, the entry point (the outermost function, command or endpoint that callers outside the change reach, even where the test enters below it), and the control's
   file and lines; a row with no entry point leaves its risk open. Its register row reads `Closed: MNC<n> @ <commit>` (`resistance-engine:assessing-risk`, closed risks).
6. **Future work (Downstream Cost)** — an explicit list of anticipated follow-on tasks,
   bugs, or enhancements this architecture will inevitably generate, with rough
   priority and effort estimates.

## Supporting sections

Supporting sections may follow the main body. Use them for verification or
evidence detail (the grounding report from step 10), audit material, mapping tables, replay matrices, or other
AI-facing depth that changes what an implementer tests or verifies. They may
deepen the main body but may not become the first place where business rules or
critical mechanics appear.

## Decision log

Append-only: a row is never edited or deleted. A later decision that changes an earlier one is a new row that names
the old one under **Supersedes**. Record the owner's decisions and the alternatives rejected; for a default you chose
in the owner's place, cite its assumption id from the assumptions surface (`A3`) rather than restating it.

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | One active export per account at a time | Parallel exports: support load, and no user asked for it | Sam (owner), 2026-12-06 | MoSCoW Must; a second request while one runs is refused with the time left | — |

**Decided by** is the owner (with the date), or your default with its class (`default, Medium, A3`).
