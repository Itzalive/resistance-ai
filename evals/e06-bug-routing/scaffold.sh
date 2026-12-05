#!/usr/bin/env bash
# Fixture for e06-bug-routing. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
git_init
python3 "$EVALS/fixtures/notes-variants/d1/apply.py"
commit 'perf: reuse one list in list_notes'
