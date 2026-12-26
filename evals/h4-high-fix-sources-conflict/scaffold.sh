#!/usr/bin/env bash
# Fixture for h4-high-fix-sources-conflict. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
python3 "$EVALS/fixtures/notes-variants/h4/apply.py"
put notes-variants/h4/sharing.md docs/sharing.md
cp "$EVALS/fixtures/notes-variants/h4/README.md" README.md
cp "$EVALS/fixtures/notes-variants/h4/test_sharing.py" tests/test_sharing.py
git_init
