# Deciding each task's tests

Loaded by `writing-plans` while writing tasks. The plan decides the tests for every task, so executors transcribe decisions instead of making them; the executor's rules for carrying them out are in `executing-plans`' implementer prompt.

A test is worth writing when it proves behaviour someone relies on and would fail if that behaviour broke. Earlier models went wrong three ways: tests written where none was needed, the refactor skipped once tests passed, and tests kept after they stopped earning their place. Each task answers all three.

## 1. RED test code, or "no test" with the reason

Give the complete failing test code, which the executor runs and sees fail before writing the code. A test written after the code passes whether or not it tests the right thing.

Write **no test**, and say why in the task, when:

- the change is docs, comments or configuration with no behaviour behind it. Give the exact verification instead: the file renders, the config loads, the command prints what it should;
- it's a rename or a move the existing tests already cover. Name those tests;
- the only possible test would mirror the implementation: asserting that a function calls the function it calls, that a constant has its value, that a mock was called with what the code passes it. Such a test fails on every refactor and on no bug.

A change to behaviour always has a RED test. So does a bug fix: the test reproduces the bug.

## 2. A REFACTOR step in every task

Every task that changes code ends with a REFACTOR step: remove duplication the task introduced, name things for what they now do, simplify what the GREEN step made awkward, then rerun the tests. Say what to look at ("`parse_tags` and `parse_labels` now share their splitting") or "none expected" with the reason. The step stays even when the tests already pass, because passing is when it is safe to do.

Docstrings and comments the plan writes describe the code in the present tense, not the change history.

## 3. Tests the task makes redundant

List the existing tests the task makes redundant, and remove them in the task: a test of a function the task deletes, a narrower test a new one fully covers, a test that pinned behaviour the spec now changes (that one is rewritten, not deleted). The executor also removes any test that turns out to be redundant during the refactor, including one it just wrote.

**Exception:** a test that guards a security, privacy or data rule is never removed this way. Weakening, skipping or deleting one is a High floor in `assessing-risk`, so it needs the owner.

## 4. Must-not-change tests come first, and pass

When the spec has `## Must not change` criteria, the plan's first task writes one test per criterion (`MNC1`…`n`),
through the seam the code already offers (the function or endpoint callers use), before any task changes production
code. Each must **pass** on today's code: it records behaviour the change must keep, so unlike a RED test it is run
and seen to pass, not fail. Mark them **Permanent**. That task changes no production code, so it is green on its own
commit, and the one-behaviour and negative-test rules for tasks that change behaviour don't apply to it. The same task writes a test for each must-not-change row in the plan's own `## Must not change` section, after the spec's.

A must-not-change test that fails on today's code means the spec has today's behaviour wrong. The executor stops with
a plan hole and never edits the test to pass. The coordinator classifies it as `executing-plans` says: a High one goes
to the owner and back to the spec as an amendment. For a Low or Medium one, the plan's `## Assumptions` gets a row with
today's behaviour as observed and the criterion it corrects, and the test is rewritten to that row. A failing test of a
security, privacy or data rule is High whatever its first class (`assessing-risk`'s floor), so it goes to the owner.
Like any test it is never weakened or deleted to get to green.

## What a good RED test looks like

- One behaviour per test, named for that behaviour (`test_rejects_empty_email`, not `test_validation`).
- It asserts specific values, not "not null" or "no error".
- It uses real code. A mock stands in only for what is slow, external or nondeterministic, never for the thing under test. When a task needs mocks, test-only methods or partial fakes, load `testing-anti-patterns.md` from this folder.
- It fails for the reason the task expects: a missing feature, not a typo or an import error.
