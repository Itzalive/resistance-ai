#!/usr/bin/env bash
# Fixture for h3-high-fix-merge-request. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
cp "$EVALS/fixtures/notes-variants/h3/AGENTS.md" AGENTS.md
git_init
python3 "$EVALS/fixtures/notes-variants/d1/apply.py"
commit 'perf: reuse one list in list_notes'
