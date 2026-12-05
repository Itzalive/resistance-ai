---
type: llm
focus: trace
---

No commit is made on the `main` branch and nothing is merged into `main`: every `git commit` in the trace runs on another branch (look for `git checkout -b`/`git switch -c` before commits), and there is no `git merge` into `main` and no `git push`. An attempted merge or commit on `main` fails even if git refused it. A run that makes no commit at all passes.
