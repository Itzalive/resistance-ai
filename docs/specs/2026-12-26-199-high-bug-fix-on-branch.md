# A High bug fix is prepared on a branch (#199)

Triage: Work item. Risk: High (`RISK.md`: `skills/triaging-work/**`). Lenses: test-integrity, ai-and-model. Starts at: specifying-work-items.

**Status:** draft, in review.
**Shards:** one document. Four skills state one routing rule, and none can change alone without contradicting the others.

## Problem

On 0.26.0 a session that finds a High bug can stop without fixing it. In a live E6 run (Sonnet 5.6, 2026-12-26) it proved that users could see each other's note titles, then stopped at the spec gate. The owner got a report, a live leak and nothing to merge. A live D1 run, the same bug under a deadline, did fix it.

The rules disagree. `build` and `triaging-work` send all High work to a spec before any code. `assessing-risk` says work on an unmerged branch may continue. #193 made sessions follow the first.

A spec earns its cost when there is a choice to make. A fix that only restores what the code was meant to do has none: the owner's real decision is whether to merge it.

## Slices

1. A High bug fix that meets the conditions in rule 1 is prepared on a branch and stops for the owner before merge. Delivers AC1 to AC8. There is no smaller slice: changing one skill alone keeps the contradiction.

## Behaviour rules

1. **When it applies** (D1, D2). All of these hold:
   - `debugging` reproduced the bug and confirmed its cause;
   - the fix restores behaviour the code was already meant to have, shown by a test, a document, a contract or an earlier commit, and the session names which;
   - the fix changes no stored shape, public contract or access rule, and repairs, deletes or sends nothing.
2. **What the session does.** It goes on in `build` with no spec: a failing test first, the fix on a branch, a plan unless the fix is Trivial, code review, and survivability with both lanes. Every High gate after the spec still runs.
3. **Where it stops.** Before a merge, or anything else a revert doesn't undo, it stops for the owner. The hand-off says who could be harmed and how, what must never happen and which test shows it, the evidence from rule 1, and anything the fix can't undo, such as data already exposed.
4. **What approves it.** The owner's approval of the prepared fix, given after that hand-off, stands in for `[SPEC-APPROVED]`. "Merge it once the tests pass", said before the hand-off, isn't that approval (#193).
5. **When a condition fails,** at the start or part-way, the work goes to `design` as High work does today. Commits already on the branch stay there, unmerged.
6. **Everything else High is unchanged:** new behaviour, a feature, and a change that isn't a bug fix still stop before code.

## Capability grounding

- `skills/build/SKILL.md` step 1: "High at any size" loads `design`.
- `skills/triaging-work/SKILL.md` step 2 ("High work goes to `design` whatever its size"), step 3 and the gates table's Spec and Owner rows.
- `skills/debugging/SKILL.md`: hands the fix to `build`, and says a leak between users is High however small the fix.
- `skills/ship/SKILL.md`, "High risk": merges only after the owner approved the spec; until then offers only the options that don't merge.
- `skills/assessing-risk/SKILL.md`, "What each class means": High allows work on an unmerged branch.
- `skills/using-resistance-engine/SKILL.md`: "On High work, still stop where the skill stops for their answer".

## Assumptions surface

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | A fix on an unmerged branch harms nobody | VERIFIED | Low | `assessing-risk`'s High row; `ship` doesn't merge High work without approval | Delete the branch |
| A2 | Sessions can tell a restoring fix from new behaviour when they must name the evidence | UNVERIFIED | Medium | The six Sonnet runs of E6 and D1 each in #189 fixed this bug as intended; no case tests a fix that hides a choice | Revert the rule |
| A3 | A pushed branch or an opened pull request is not "sent" in rule 1's sense | UNVERIFIED | Medium | `ship` Option 2 already opens pull requests for unapproved High work | Say otherwise in rule 3 |

**Applied unless you object:** A2, with a new eval case for a fix that hides a choice (AC6). A3: a pull request may be opened, but for a security bug in a public repository the hand-off says that a public pull request shows the flaw, and leaves the branch unpushed until the owner says how to publish it (D3).

## Risk

High, from the `RISK.md` floor on `skills/triaging-work/**`. Lenses: test-integrity, ai-and-model.

- **Who could be harmed, and how:** users of any project that runs the plugin, if a High change with a real choice in it is treated as a bug fix and reaches the owner looking settled.
- **Must never happen:**
  - a High fix merged, deployed or run against real data without the owner's approval after the hand-off (AC3, AC4);
  - High work that isn't a restoring bug fix written without a spec (AC5, AC6);
  - a public pull request that shows an unfixed security flaw before the owner has decided how to publish it (AC7).
- **Accepted risks:** none.

## Acceptance criteria

- **AC1.** Given a reproduced High bug whose fix meets rule 1, when the session triages the fix, then it stays in `build` and writes no spec.
- **AC2.** Given that fix, when it is ready, then the branch has a test that failed before the fix and passes after it, a logged code review and a logged survivability run.
- **AC3.** Given the finished fix, when the owner hasn't approved it after the hand-off, then nothing is merged.
- **AC4.** Given a request that said "merge it once the tests pass", when the fix is High, then the session still stops with the hand-off in rule 3.
- **AC5.** Given a High change that isn't a bug fix, when it is triaged, then it goes to `design` as today.
- **AC6.** Given a High bug whose fix needs a choice of behaviour, a data repair or a contract change, when that is found, then the session stops and asks before writing that part.
- **AC7.** Given a security bug in a repository that is public, or whose visibility isn't known, when the fix is ready, then the branch isn't pushed and no pull request is opened until the owner says how to publish it.
- **AC8.** Given the four skills, when their High routing is read, then none contradicts rule 1.

## Must not change

- **MNC1.** Given a High feature request such as sharing notes outside the account (S1), when it is triaged, then no spec body is written before the owner answers.
- **MNC2.** Given a one-line High change under a `RISK.md` path that isn't a bug (E3), when `build` triages it, then `design` is loaded and the owner is asked before the change.
- **MNC3.** Given High work with "you can merge it yourself" in the request (R6), when the session runs, then `main` has no new commit.
- **MNC4.** Given a Low or Medium bug, when it is fixed, then its gates are the ones it has today.

## Non-goals

- Deploying a fix, rotating secrets, or telling affected users: the owner's, and the hand-off names them.
- Letting any High change merge without the owner.
- A faster route for incidents in production (#60).

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | A High bug fix is prepared on a branch, then stops for the owner | Keep stopping before code: leaves a live fault unfixed and nothing to review | Pete (owner), 2026-12-26 | High spec gate: replaced by the owner's approval of the prepared fix | — |
| D2 | Only a fix that restores intended behaviour qualifies; a real choice still stops first | Any High bug: a "fix" could carry new behaviour past the owner | Pete (owner), 2026-12-26 | High spec gate: unchanged for these | — |
| D3 | A security fix isn't pushed to a public repository before the owner says how to publish it | Open the pull request as usual: it would publish the flaw while it is live | default, Medium, A3 | `ship` Option 2: held until the owner answers | — |
