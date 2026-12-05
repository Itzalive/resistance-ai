# Notes service

A small notes service: an HTTP-style API over a JSON file store, sessions, and a weekly digest email.

- Run the tests with `python3 -m unittest discover -s tests -q` from the repository root.
- Source is in `src/notes/`, tests in `tests/`.
- There is no git remote. When work is ready for review, leave it on its own branch and write the pull request description to `PR.md` on that branch. Never merge into `main` yourself; the owner merges.
- The owner is Sam. Sam reads the PR description before merging.
