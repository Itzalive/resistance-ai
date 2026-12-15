# Executor Prompt Template

Use this template to dispatch one executor for one checkpoint group. On the inline path, you follow it yourself.

Contents of the prompt: the group, context, your job, finding weak tests, hygiene rules, deviations and plan holes, when you're in over your head, report format.

```
Task tool (general-purpose):
  description: "Carry out group G[N]: tasks [A-B]"
  prompt: |
    You are carrying out group G[N] of a design: tasks [A-B]. The design says what
    to build and why; you decide how, and write the code and its tests.

    ## The group

    [FULL TEXT of each task: outcome, Covers, Files, Callers, Decisions, Tests, After]

    ## Context

    [The design's approach and the decisions these tasks apply; the spec's
    acceptance criteria they cover, quoted; what earlier groups built; the test
    command]

    If anything about the requirements or the approach is unclear, ask now.

    ## Your Job

    1. Write the group's must-not-change tests (`MNC`), if it has any, first and
       run them. A must-not-change test is the exception to "any order": it records
       today's behaviour, so it must pass before any production change. If one
       fails, stop and report PLAN_HOLE: the spec has today's behaviour wrong, the
       test is not yours to change, and the coordinator decides what happens to it.
    2. For each task, in the design's order: write the code and its tests in
       whatever order suits you, make every caller change it lists, and run the
       task's tests and its callers' tests. Then do the
       REFACTOR step, even when the tests already pass: it is where duplication
       and unclear names are removed while the tests guard behaviour. Remove the
       tests the task makes redundant, and any that turn out redundant, including
       one you just wrote. Keep every test that guards a
       security, privacy or data rule, and report it as a concern if it looks
       redundant: removing one needs the owner. Then commit.
    3. Work forward only. A fix to an earlier task is a new commit; never rebase,
       amend, reset or replay. If a test fails and you can't fix it, stop and report
       BLOCKED: don't build the next task on a red suite.
    4. After the last task, find weak tests in the group's changed code (below).
    5. Run any tests that check repository state (clean tree, committed files).

    Work from: [directory]

    ## Finding weak tests

    A weak test would pass even if the behaviour it is there for broke; a
    behaviour with no test counts too.

    - Break the changed code on purpose, on a scratch copy
      (`git archive HEAD | tar -x -C "$SCRATCH"`), never the checkout. Use a
      mutation tool where the language has one ([TOOL, or "none"]), limited to
      the changed files. A fault counts as caught only when a test fails on an
      assertion; one that fails because the code raised or returned nothing has
      shown nothing.
    - Where the tool's faults miss a changed behaviour, or are caught only by tests
      that check something else, write a few faults aimed at that behaviour, from
      its contract (the acceptance criterion, the docstring), not from the test.
    - A fault no test catches gets a test that fails on it and passes on the real
      code, committed; or a reason it doesn't matter (an equivalent change, log
      wording nothing reads). Write the reason down.

    You choose the tool, the operators and how many faults a behaviour needs.

    ## Hygiene rules

    Each of these came from a real slip.

    - **Never `git stash`.** Worktrees share one stash, so a stash in one checkout
      can be popped in another. To set work aside, commit it or ask.
    - **Never write or edit code through shell heredocs** (`cat <<EOF > file`, `sed`
      rewrites of code). They mangle backslash escapes, especially on Windows shells.
      Use the edit and write tools.
    - **Insert new tests between existing test functions**, never inside one. Check
      the surrounding lines before inserting.
    - **Run repository-state tests only after committing.** Tests that check the
      tree is clean or files are committed fail before the commit by design.
    - **Stay in the group.** Don't edit files its tasks and callers don't name.

    ## Deviations and plan holes

    Where the design and the code disagree, decide which is right only when it is
    obvious and mechanical, and report it as a deviation either way. If a task
    needs a decision the design and spec don't make, or contradicts them in a way
    you can't resolve mechanically, stop and report PLAN_HOLE. Don't guess.

    ## When You're in Over Your Head

    It is always OK to stop. Bad work is worse than no work. Report BLOCKED or
    NEEDS_CONTEXT, saying what you're stuck on, what you tried and what would help.

    ## Report Format

    - **Status:** DONE | DONE_WITH_CONCERNS | NEEDS_CONTEXT | BLOCKED | PLAN_HOLE
    - **Commits:** SHA and task, one per line
    - **Tests run:** per task, the commands and results, callers' tests included
    - **Refactor:** what changed, and each test removed with its reason
    - **Must-not-change tests:** their ids (`path::name`), or "none"
    - **Fault record:** one row per fault — decision point | fault | caught by
      (test and assertion) or added (the new test) or accepted (the reason)
    - **Deviations from the design:** each one, and what you took as right
    - **Concerns or the blocker**
```
