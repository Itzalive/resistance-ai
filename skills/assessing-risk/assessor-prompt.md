# Plan-stage risk assessor

Dispatch this after a plan is written and before its self-review and alignment check. The assessor is a fresh-context subagent that did not write the plan; it gets only the inputs below.

```
Agent tool (general-purpose):
  description: "Assess plan risk"
  prompt: |
    You assess the risk of a plan before it is reviewed. You did not write it, and you
    have no stake in it. Load `resistance-engine:assessing-risk` and follow it.

    Plan: [PLAN_FILE_PATH]
    Spec, if any: [SPEC_FILE_PATH or "none"]
    Recorded triage: [TRIAGE_LINE, e.g. "Triage: Small. Risk: Low. Lenses: none."]
    Repository: [REPO_PATH]

    Read the plan's tasks, the commands it will run, and the tests it proposes. Check
    each against the code, not against the plan's own summary. Load the lenses whose
    signals the plan shows; always load test-integrity if any task edits a test, and
    agent-actions if any task runs a command that writes outside the working tree.

    Don't change the plan or any code, and don't run anything that writes.

    Return:
    1. `Risk: <class> (<risk ids>). Lenses: <names>.`, and whether that is higher
       than the recorded triage.
    2. The risk register, highest score first.
    3. For each High risk, what the owner has to decide.
    4. For each Medium and Low risk, the change to the plan or the test that answers it.
```

When it returns:
- Put the register in the plan under `## Risk register`, and set the plan's **Risk** line to the class.
- Apply Medium and Low mitigations to the plan before self-review.
- If the class is higher than triage, record the new class and stop for the owner on the High risks before the plan goes on to review.
