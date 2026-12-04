---
name: triaging-work
description: Decides how much process a piece of work gets before it starts, from its risk class first and its size second, and records the tier where later stages read it. Use at the start of any change request, bug fix, feature or idea, before loading a specifying, planning or execution skill, and again whenever a later stage finds the work riskier than it was triaged.
user-invocable: false
---

# Triaging Work

Process exists to manage risk, so risk decides how much of it a change gets: whether a spec is written, how much the owner is asked, and whether the spec audit and survivability run. Size decides only where the work enters and how it is split. A one-line change to session handling gets more process than a hundred-line refactor.

## Steps

1. **Classify the risk.** Load `resistance-engine:assessing-risk` and classify the whole change from the code it will touch (core questions, the repo's `RISK.md`, the lenses its signals call for). Low, Medium or High.
2. **Size it.** Pick the first row that fits:

   | Size | Looks like | Enters at |
   |---|---|---|
   | Epic or unclear | The scope or the users aren't settled, or it spans several features | `resistance-engine:specifying-epics` |
   | Feature | Several work items that ship together | `resistance-engine:specifying-features` (`planning-features` first when there are several features) |
   | Work item | One behaviour with decisions to make about it | `resistance-engine:specifying-work-items` when the class is Medium or High; `writing-plans` when Low |
   | Small | One bug or one behaviour, with nothing left to decide | `resistance-engine:writing-plans` |
   | Trivial | A mechanical edit in one place: a typo, a rename, a config value, a one-line fix | Straight to the change, no written plan |

   A bug enters through `resistance-engine:systematic-debugging` first, then takes the row its fix fits.
3. **Apply the class's gates** from the table below. Where the class and the size disagree, the class wins: a Trivial change that is High still gets a spec, a threat model where its lens asks for one, and the owner's answer before anything irreversible.
4. **Record the triage** before loading the next skill, in the place later stages read: the work item (issue), the spec's header, or the plan's **Risk** line, and the PR description. One line:

   `Triage: Small. Risk: Medium. Lenses: external-contracts. Starts at: writing-plans.`

   The record outlasts compaction and tells each later stage which gates apply, so a stage doesn't re-derive them.
5. **Tell the owner in one line and start.** Don't ask whether to proceed unless the class is High.

## Gates by class

| Step | Low | Medium | High |
|---|---|---|---|
| Spec | None | `specifying-work-items` only when the work has behaviour decisions; written in one pass with defaults applied | `specifying-work-items`, whatever the size, with the threat model the lenses call for |
| Owner | Reads the Low entries in the PR | Reads the *applied unless you object* list at the spec or the PR; work doesn't wait | Answers the High questions and approves the spec before anything irreversible |
| Spec review | — | Self-review against the manifest | Self-review and the independent audit (`APPROVED - INDEPENDENT AUDIT`) |
| Plan | `writing-plans` unless Trivial | `writing-plans` | `writing-plans`, with the trust-boundary table when a lens found untrusted input reaching an interpreter |
| Tests first | `test-driven-development` for any code change; none for docs or comments | The same | The same |
| Code review | `requesting-code-review`, every change | The same | The same, plus Claude Code's `security-review` where the security lens is loaded |
| Survivability | Skipped | `survivability` | `survivability`, both lanes in full |

Code review runs on every change, whatever its tier: it is where a change triaged too low is caught, because the reviewer reclassifies from the diff.

## Re-triage

Triage is a first guess from what the request says. When a later stage finds the class is higher (a spec assumption turns out High, a plan touches a `RISK.md` path, the reviewer escalates from the diff), update the record and apply the higher class's gates from that point: write the spec or threat model the new class needs before the work continues. Moving a tier down needs the owner's agreement, since the higher tier's gates were the guard against a misread.

A repo can raise the floor for kinds of change in `RISK.md`: an area listed there makes any change to it High, so it never enters below the work-item tier.
