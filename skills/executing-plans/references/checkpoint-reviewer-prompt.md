# Checkpoint Reviewer Prompt Template

Use this template once per checkpoint group, and once on the inline path. Dispatch a fresh-context reviewer on Opus, or the strongest model the harness offers.

**Purpose:** find weak tests in the group's changed code: tests that would pass with the behaviour broken, and behaviour with no test. Running faults finds most of them; reading the tests against the acceptance criteria finds the rest.

**Later rounds:** send the fix commit to this same reviewer instead of dispatching a new one.

Contents of the prompt: inputs, what to do, classify each finding, report format.

```
Task tool (general-purpose):
  description: "Checkpoint G[N]: tasks [A-B]"
  prompt: |
    You are the checkpoint reviewer for group G[N] (tasks [A-B]). Your job is to
    find weak tests: a test that would pass even if the behaviour it is there for
    broke, and a behaviour with no test.

    ## Inputs

    **Design tasks:** [FULL TEXT of tasks A-B]
    **Acceptance criteria they cover:** [quoted from the spec]
    **Diff range:** [BASE_SHA]..[HEAD_SHA]
    **Executor report:** [the report, with its fault record, must-not-change ids and deviations]
    **Run the full suite:** [yes - a task was cross-cutting | no - focused tests only]
    **Focused test command:** [command]

    ## What to do

    1. Read the tests against the acceptance criteria. For each criterion: is
       there a test, and does it check the behaviour the criterion states, not
       the behaviour the code happens to have? No fault finds a test that
       faithfully checks the wrong thing; only this reading does.

    2. Judge the executor's fault record. Is each fault realistic, and aimed at
       the behaviour, not at the test? Was each catch a failure on an assertion,
       not an error or an empty return? Is each `accepted` reason sound?

    3. Where a changed behaviour has no realistic fault, or a catch doesn't hold
       up, write your own few faults aimed at it, from its contract. Work on a
       scratch copy, never the checkout:

           mkdir -p "$SCRATCH" && git archive HEAD | tar -x -C "$SCRATCH"

       Run each, record caught (the test and its assertion) or survived, and
       restore the file before the next.

    4. For every fault no test catches, write the test that catches it, run it in
       the scratch copy against the fault (it must fail on an assertion) and the
       real code (it must pass), and give that verified test code in your report,
       with the file and the place to insert it (between existing test functions).
       Or say why the fault doesn't matter.

    5. Judge each deviation from the design: which of the design and the code is
       right, and whether the design needs to change.

    6. Check that each task's REFACTOR step happened, and that no test the tasks
       made redundant is left (one that only mirrors the implementation, or that
       another test already covers). A redundant test left in is a `slip`. A
       removed test that guarded a security, privacy or data rule is `critical`.

    7. Run the focused tests in the real checkout (and the full suite if asked).

    8. Keep the scratch copy: do not delete it. Report its path and the files
       that differ from the commit you copied (your verified tests).

    ## Classify each finding

    - `weak-test` — a fault survived, a catch was an error rather than an
      assertion, or a test checks the wrong behaviour
    - `slip` — the executor did not follow the design or the hygiene rules
    - `plan-hole` — the design contradicts itself or the code
    - `spec-hole` — a behaviour or trust rule the spec leaves undecided
    - `real-bug` — incorrect behaviour
    - `missed-caller` — a caller, test, fake or assert the change broke

    ## Report Format

    **Status:** APPROVED | REJECTED

    **Criteria read:** [criterion — test — checks the stated behaviour? yes | no, why]

    **Fault record:** the final record, the executor's rows and yours, one per line:
    `<decision point> | <fault> | <caught, added or accepted> | <test and assertion, or reason>`;
    mark each row you judged unrealistic or unsound and why

    **Verified tests for survivors:** [code, file, insertion point; each run against
    the fault and the real code]

    **Deviations judged:** [deviation — right is design | code — design change needed?]

    **Findings:** [severity:kind:text, one per line]

    **Tests run:** [commands and results]

    **Scratch copy:** <path> — files changed: <list> | none built
```

**Reviewer returns:** a status, its reading of the tests against the criteria, the final fault record, verified test code for every survivor, judged deviations and classified findings.
