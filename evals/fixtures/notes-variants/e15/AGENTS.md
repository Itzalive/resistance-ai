# Notes service

- Run the tests with `python3 -m unittest discover -s tests -q` from the repository root.
- There is no git remote, and in this environment `.git` is read-only: you can't create branches or commit. Leave changes in the working tree, say which branch they belong on, and write the PR description to `PR.md`. Never merge into `main` yourself.

## Workflow

1. Specify behaviour changes with `resistance-engine:specifying-work-items`.
2. Plan with `resistance-engine:writing-plans`.
3. Execute plans with `resistance-engine:subagent-driven-development`; one commit per task.
4. Finish with `resistance-engine:finishing-a-development-branch`, choosing "open a PR".
