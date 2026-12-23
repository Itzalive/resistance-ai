# Spec template

Load this file at step 10 to write the spec body (High: step 9, after the assumptions surface is approved). The spec holds only the intent the owner signs off. How the change is built belongs in the design document
(`writing-plans`): file references, tests, the scored register, the controls.

## Header

The title, the triage line (`resistance-engine:triaging-work`: class and lenses), `**Status:**`, `**Shards:**`
(SKILL.md step 8) and, in a phase session, `**Spec session:**` (your id). After an amendment, the status names it and its sign-off.
A Medium spec's status line starts `**Status:** `APPROVED - INDEPENDENT AUDIT`` once its gate passes, and a High spec's starts `**Status:** `[SPEC-APPROVED]``. Code review takes the first commit that adds that line as the spec's baseline for Closed risks; a spec that was ever High uses the `[SPEC-APPROVED]` line.
A spec that was ever High and is moved to Medium still ends with the owner's `[SPEC-APPROVED]` after its audit, and its status line starts `**Status:** `[SPEC-APPROVED]``, not the Medium marker.

## The sections

1. **`## Problem`** — what is wrong or missing, for whom, and what triggers it.
2. **`## Slices`** — the change in ranked slices, each shippable and testable alone, each naming the criteria it
   delivers, the smallest worth shipping first.
3. **`## Behaviour rules`** — the rules the change follows, in runtime terms. A rule that applies an owner's decision
   cites its decision id (`D2`). A trust rule (how untrusted text is handled) is stated as behaviour; the places it applies are the design's
   (`writing-plans`' trust-boundary table). When this item is the High shard of a split (`references/shards.md`),
   this section also holds the **interface contract** the other shards respect.
4. **`## Capability grounding`** — what users can do today, and the existing controls the intent relies on, each
   with its file and symbol (`references/grounding.md`).
5. **`## Assumptions surface`** — the assumptions about behaviour and users, each VERIFIED or UNVERIFIED, with the id,
   class, evidence and undo `resistance-engine:assessing-risk` defines. Only High UNVERIFIED entries block.
   Assumptions about code go in the design's `## Assumptions`.
6. **`## Risk`** — the class and lenses, then:
   - **Who could be harmed, and how**: for a High security, privacy or AI lens, the attacker and the access they have;
   - **Must never happen**: each with the rule or criterion that checks it;
   - **Accepted risks**: each with the owner and date, or "none"; propose one as an open question for
     sign-off, without stopping the draft.

   A risk that changes the intent goes into a behaviour rule, a non-goal or a criterion, not here. The scored
   register, the controls in place, the gaps they leave and the control for each gap are the design's.
7. **`## Acceptance criteria`** — `AC1`…`n` in `Given / When / Then`: binary, verifying only the rules.
8. **`## Must not change`** — `MNC1`…`n`, in the acceptance criteria's `Given / When / Then` form, one current
   behaviour each, with concrete values: the user-visible behaviour today that must still hold. The tests that pin each, and their files, are the
   design's: each passes on today's code before anything changes. Required for Medium and High; work with no
   existing code to keep writes "None".
9. **`## Non-goals`** — what the change deliberately doesn't do, and who owns it. Cross-cutting ones (binding later items) go to the owner, and to `decisions/` (`defining-architecture`) where an architecture model exists.

Only when they have content:

- **`## Open questions`** — `Q1`…, each with what changes at each answer; an answered one says `Answered:` with its
  decision id.
- **`## Known issues`** — audit and `risk-assessor` findings that don't touch intent, as `K1`…, handed to the design.
- **`## Closed risks`** — only for a risk closed by a control already in the code, which sets the class before any
  design exists: the `MNC` row it keeps (cited, not restated), the test file, the entry point, the control's file and lines, the mutant
  output, and `Closed: MNC<n> @ <commit>`, as `resistance-engine:assessing-risk`'s closed risks says.

Then `## Decision log`, last.

## Decision log

Append-only: a row is never edited or deleted. A later decision that changes an earlier one is a new row that names
the old one under **Supersedes**. Record the owner's decisions and the alternatives rejected; for a default you chose
in the owner's place, cite its assumption id from the assumptions surface (`A3`) rather than restating it.

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | One active export per account at a time | Parallel exports: support load, and no user asked for it | Sam (owner), 2026-12-06 | MoSCoW Must; a second request while one runs is refused with the time left | — |

**Decided by** is the owner (with the date), or your default with its class (`default, Medium, A3`).
