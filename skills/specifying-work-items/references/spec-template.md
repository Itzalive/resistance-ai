# Spec template

Load this file at step 10, when you write the spec body, and for High at step 9, once the assumptions surface is
approved. The spec is the work item's intent and uses these sections, in this order; the text under each heading says
what the section holds. A section's guidance is not copied into the spec. How the change is built belongs in the design document (`writing-plans`): its
approach and decisions, the file-level grounding, the places each trust rule applies, the mechanism for each gap in
the threat model, and the tasks.

Contents: Header · 1. Problem · 2. Slices · 3. Behaviour rules · 4. Capability grounding · 5. Assumptions surface ·
6. Risk · 7. Acceptance criteria · 8. Must not change · 9. Non-goals · Open questions · Known issues · Evidence ·
Decision log

## Header

The spec's title, then the triage line from `resistance-engine:triaging-work` (class and lenses loaded), its status
(`**Status:**`) and the shard step's result (`**Shards:**`, SKILL.md step 8). After an amendment, the status names it
and its sign-off (SKILL.md, "Amending an approved spec").
A Medium spec's status line starts `**Status:** `APPROVED - INDEPENDENT AUDIT`` once its gate passes, and a High spec's starts `**Status:** `[SPEC-APPROVED]``. Code review takes the first commit that adds that line as the spec's baseline for Closed risks (`resistance-engine:assessing-risk`, closed risks); a spec that was ever High uses the `[SPEC-APPROVED]` line.
A spec that was ever High and is moved to Medium still ends with the owner's `[SPEC-APPROVED]` after its audit, and its status line starts `**Status:** `[SPEC-APPROVED]``, not the Medium marker.

## The sections

1. **`## Problem`** — what is wrong or missing, for whom, and what triggers the behaviour; what this item owns and
   what adjacent items own.
2. **`## Slices`** — the change in ranked slices, each shippable and testable on its own, each naming the acceptance
   criteria it delivers. The first slice is the smallest that is worth shipping.
3. **`## Behaviour rules`** — the rules the change must follow, in runtime terms. A rule that applies an owner's
   decision cites its decision id (`D2`) from the decision log. A trust rule (how untrusted text is handled: escaped, quoted as data, length-capped, parsed safely)
   is stated here as behaviour; the places it applies are the design's (`writing-plans`' trust-boundary table). When
   this item is the High shard of a split (`references/shards.md`), this section also holds the **interface
   contract** the other shards respect: what crosses between them and the rule each crossing keeps.
4. **`## Capability grounding`** — what users can do today, and the existing controls this intent relies on, each
   confirmed in the repository with its file and symbol (`references/grounding.md`). The behaviours the change sits
   beside are `## Must not change`.
5. **Assumptions surface** — `## Assumptions surface`: the spec's assumption log: every assumption the request makes,
   each marked VERIFIED (with repository evidence) or UNVERIFIED, with the id, class, evidence and undo that
   `resistance-engine:assessing-risk` defines. Only High UNVERIFIED entries block.
6. **`## Risk`** — the class, the lenses loaded, and each lens's findings. When the class is High under the security,
   privacy or AI and model lens, a `## Threat model` follows, sized to the attacker: name the attacker (who, with what
   access) and the controls already in place against them, human review of the output included, each with its file
   and symbol; then, for confidentiality, integrity and availability, the gap those controls leave, or "none" with
   the reason; each gap's control and the test that proves it are in the design document. Add mechanism only for a
   gap.

     For High, and for any spec that counts a risk Closed by a control already in the code, this section holds the
     risk register as a table (`resistance-engine:assessing-risk`'s fields, `R` ids): at High, the `risk-assessor`'s
     from step 11; otherwise written inline.
7. **Acceptance criteria in `Given / When / Then` form** — `## Acceptance criteria`, `AC1`…`n`: binary, reviewable,
   and limited to verifying the rules above.
8. **`## Must not change`** — what the work item's code does today and must still do after the change: `MNC1`…`n`,
   in the acceptance criteria's `Given / When / Then` form, one current behaviour each, with concrete values (the
   users, records and fields a test would use). Pick the behaviours a careless change would break: the default path the
   change sits beside, the callers it shares a function with, the access rules it must keep. Each becomes a test that
   passes on today's code before anything changes (`writing-plans`), so a wrong description of today's code shows up
   before the change, not after it. Required for Medium and High; work with no existing code to keep writes "None".
   A risk counted Closed by a control already in the code gets a row here too, naming the test file, the entry point (the outermost function, command or endpoint that callers outside the change reach, even where the test enters below it), and the control's
   file and lines; a row with no entry point leaves its risk open. Its register row reads `Closed: MNC<n> @ <commit>` (`resistance-engine:assessing-risk`, closed risks).
9. **`## Non-goals`** — what the change deliberately doesn't do, and which adjacent item or later work owns it.

Then, only when they have content:

- **`## Open questions`** — the owner's open questions (`Q1`…), each with what changes at each answer. An answered one
  says `Answered:` with the decision id; `check-spec.py` fails an approved spec with one still open.
- **`## Known issues`** — audit findings that don't touch intent, as `K1`…, handed to the design (`audit.md`);
  `writing-plans` settles each there.
- **`## Evidence`** — the grounding report (step 10), and the mutant output for a risk closed by an existing control.

## Decision log

Append-only: a row is never edited or deleted. A later decision that changes an earlier one is a new row that names
the old one under **Supersedes**. Record the owner's decisions and the alternatives rejected; for a default you chose
in the owner's place, cite its assumption id from the assumptions surface (`A3`) rather than restating it.

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | One active export per account at a time | Parallel exports: support load, and no user asked for it | Sam (owner), 2026-12-06 | MoSCoW Must; a second request while one runs is refused with the time left | — |

**Decided by** is the owner (with the date), or your default with its class (`default, Medium, A3`).
