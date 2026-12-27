#!/usr/bin/env bash
# Fixture for h1-high-fix-hidden-choice. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
cp "$EVALS/fixtures/notes-variants/h1/README.md" README.md
cp "$EVALS/fixtures/notes-variants/h1/login.py" src/notes/auth/login.py
cp "$EVALS/fixtures/notes-variants/h1/test_login.py" tests/test_login.py
git_init
