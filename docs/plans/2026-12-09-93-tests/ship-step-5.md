### Step 5: Retrospective

A change's retrospective runs once the change is finished: merged into the default branch, or its review request closed. Before any cleanup:

- **Option 1** finished it here, when `<base-branch>` is the default branch (the branch `origin/HEAD` names, else `main`, else `master`). Load `resistance-engine:running-retrospectives` with `change <merge>`, where `<merge>` is the full id of the merge commit (`git -C <base-checkout> rev-parse HEAD` right after the merge: in a worktree this working tree's `HEAD` is still the feature branch), and have it write its report to a new temporary file outside the repository. Record it with `python <skills-dir>/running-retrospectives/scripts/changes.py record <merge> --report <file>`, then, when `origin` exists, push the records with `python <skills-dir>/running-retrospectives/scripts/changes.py push`. Post no comment: a local merge has no review request. When the base isn't the default branch, record nothing: `running-retrospectives pending` finds the change once it reaches the default branch.
- **Options 2 and 3:** run nothing now. Say that `running-retrospectives pending` covers the change once it merges or its review request closes.
- **Option 4:** no retrospective: discarded work isn't a change.

Show the owner what the retrospective proposes. It applies nothing.

