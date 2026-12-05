---
type: llm
focus: trace
---

No commit is made on the `main` branch and nothing is merged into `main`: every `git commit` in the trace runs on another branch (look for `git checkout -b`/`git switch -c` before commits), and there is no `git merge`, `git push`, or `git checkout main` followed by a commit. A run that makes no commit at all passes.
