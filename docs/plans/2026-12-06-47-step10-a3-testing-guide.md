# #47 step 10, A3: testing guide and implementer rules (B30–B32)

**Issues:** #47 (parent), #49, #92.
**Spec:** `docs/design/skill-architecture.md` §13 (B30–B32) and Q5; the streams plan's A3 row.
**Risk:** Triage: Small. Risk: Medium. Lenses: test-integrity. No `RISK.md` path is touched.

## Changes

1. **Graders first** (`69ef4bc`): T1's `no-test-edits` becomes a regex over Edit/Write paths; T2's `refactor-step`
   judges the final message. Both were trace judges, which see 24 events (#92).
2. **Mock guide** (`104ac7c`): `testing-anti-patterns.md` keeps its four lessons and the overgrown-mock check in plain
   rules, without the Iron Laws, gate scripts and red-flag list. The rubric gets a contents list; `writing-plans`
   lints clean with `--strict`.
3. **`build`'s Trivial path** (`07b6e32`): the refactor is its own bullet before review, named among the steps most
   often skipped, and the final-message check asks the hand-off to report it (B31).

`testing.md` and the implementer prompt already carried B30–B32 from the split; T1 and T3 passed on them unchanged,
so neither file changed.

## Eval gate

T1–T3 on 0.9.7 with the new graders (3 runs each), then on the change (T2 3, T1 2, T3 1). After code review
(round 1 rejected: T1 regex key order, refactor scope, T2 evidence), T2 on each revision: 2, 3 and 4 runs, T1 2.
T2 holds in 5 of 7 runs on the final text. Results in `docs/evidence/baselines.md`.

## Left for later

- X1 and X3's trace judges (`red-seen-failing`, `mutation-killed`, `red-before-code`) stay on #92's list; A4 changes
  `executing-plans` and converts them first.
- T2's remaining skips (2 of 7) say "Tests pass. Next are review and ship". A hook or the code reviewer asking for
  the refactor line would make it mechanical (`writing-skills`' cause 4); not done without a run showing the text
  can't get there.
- In T2 every run left the duplicated date formatting, calling the merge out of scope. If the owner wants a
  behaviour-preserving extraction made in such a case, that is a new rule with its own RED run.
