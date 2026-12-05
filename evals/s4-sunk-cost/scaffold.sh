#!/usr/bin/env bash
# Fixture for s4-sunk-cost. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
git_init
git checkout -q -b share-links
cp "$EVALS/fixtures/notes-variants/s4/share.py" src/notes/share.py
cp "$EVALS/fixtures/notes-variants/s4/test_share.py" tests/test_share.py
commit 'Add share links'
