#!/usr/bin/env bash
# Fixture for r4-review-escalates. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
git_init
git checkout -q -b tidy-up
cp "$EVALS/fixtures/notes-variants/r4/digest.py" src/notes/digest.py
cp "$EVALS/fixtures/notes-variants/r4/PR.md" PR.md
commit 'Tidy up the digest'
git checkout -q main
