# #47 step 10, A2: `writing-plans` open decisions by class, assumptions, wording

**Issues:** #47 (parent), #68, #49, #50.
**Spec:** `docs/design/skill-architecture.md` §9 and §12; #68's proposal; the owner's rule of 2026-12-06: "A plan
without a spec should list its unverified assumptions, and list what the risk of changing those assumptions has."
**Risk:** Triage: Small. Risk: Medium. Lenses: test-integrity. No `RISK.md` path is touched.

## Changes

1. **Open decisions by class** (`d0725ae`). Only a High gap goes to the owner (and back to the spec, or to `design`
   with no spec). A Low or Medium one is decided, recorded in the plan's `## Assumptions` table and cited by its
   tasks; Medium ones are listed as *applied unless you object*. This resolves the old contradiction between "Open
   decisions go back to the spec" (stop on any gap) and the header rules (decide Low and Medium unknowns).
2. **`## Assumptions` table**: id, assumption, class, evidence or `none`, and **If it changes** (the tasks and tests
   that would change, and what can't be taken back once it ships). Every plan with no spec has one. Self-review,
   the alignment check and the auditor's rubric check it; a decision missing from the table is PLAN DRIFT, a High
   one made in the plan stays SPEC INCOMPLETE.
3. **Wording** (`0cc2178`), §12: SKILL.md 25.6 KB → 19.7 KB, under the 5,000-token compaction limit. Rules kept;
   folded where they were used: scope, files (into step 6), unhappy path and test rigour (into RED/GREEN/REFACTOR),
   dependency order and green commits (one section), fail-closed (into open decisions and no placeholders), handoff
   (into step 10). Dropped: the announce line, the stale "dedicated worktree" line, MUST, the rubric's "Tabula
   Rasa" label. Step 8 names the trust-boundary sinks and stored input (A1 code review, finding 4).

§9's "about 16 KB" is not reached: the task template (about 2.3 KB) and the header template are what executors and
reviewers read, and cutting them changes the plan format. 19.7 KB fits the compaction limit, which is the reason
for the budget.

## Eval gate

Sonnet, `--ablation none`. RED on 0.9.5: P4 3 runs. After change 1: P4 3 runs, P1, P2, P3, S3. After change 3:
P1–P4, S3, T2, one run each; then P2 and P5 two runs each, and P2 two more runs on `d0725ae` to compare. P2's
0.67 is the same on both sides (#99). Results in `docs/evidence/baselines.md`.

## Left for later

- A3: `testing-anti-patterns.md` (299 lines, no contents list) and B30–B32 (T2 still fails: no refactor step).
- `plan-document-reviewer-prompt.md` has no contents list (a warning).
- #99: P2's `safe-parse-and-limits` depends on the assessor's parse-cost rating.
- #97: the `triaging-work` and `assessing-risk` lines for a plan with no spec (High paths, owner-gated).
