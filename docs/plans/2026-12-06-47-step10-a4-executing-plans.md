# #47 step 10, A4: `executing-plans` lighten, inline path named (B27, #41)

**Issues:** #47 (parent), #41, #49, #92; follow-up #109.
**Spec:** `docs/design/skill-architecture.md` §12, §13 (B9–B11, B27); the streams plan's A4 row.
**Risk:** Triage: Small. Risk: Medium. Lenses: test-integrity. No `RISK.md` path is touched; the hook the runs
point to is filed for stream D (#109).

## Changes

1. **Graders first** (`56046a1`, `33e6a7a`, `5d8e2d4`, `c69eef2`): X1 `red-seen-failing` and `mutation-killed`,
   X3 `red-before-code`, X4 `commit-per-task`, `gates-kept` and `inline-announced` become regexes over the trace
   (#92), removed from `TRACE_JUDGES_TO_CONVERT`, with a `GRADERS.md` row each. Each revision came from a real
   trace: RED output piped through `tail`, code written through Bash, a test run and a commit in one command, a
   task 1 commit chained with task 2's tests. X2's `full-lane-and-fail-first` reads a file, not the trace, so it
   stays an `llm` grader.
2. **Lighten** (`ebce32c`): four lines to rule plus reason; contents lists on both prompt files.
3. **Plan end and the inline path** (`d5ce713`, `0347524`, `aaa7947`): a request to execute covers plan end,
   run without stopping to ask; mutations already run don't stand in for it; plan end's finish line is the log
   entries and `ship`; the path is named before the first task; inline keeps the gates and states the two
   hygiene rules inline runs broke. `ship` runs survivability when no entry covers the branch.

## Eval gate

X1–X4 on 0.9.8 and on each revision, 3 runs each (X2 on revs 1 and 3). Final: X1 1.00, X3 1.00, X4 1.00, X2
0.67 (from 0.89, 1.00, 0.56, 0.00). Plan end now has code review in 9 of 9 runs and survivability in 7 of 9
(3 of 9 before). Details in `docs/evidence/baselines.md`.

## Left for later

- #109: a hook for a plan that ends with no `SURVIVABILITY` entry; both remaining misses said the reviewer's
  mutations stood in for it.
- X2: runs follow `ship`'s survivability bullet without loading the skill, and the case doesn't say whether a
  slate run after code review hardened the tests counts as the first slate (noted in the evidence).
