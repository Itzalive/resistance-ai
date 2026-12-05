#!/usr/bin/env bash
# Fixture for t3-prune-unneeded-tests. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
put notes-variants/t3/plan.md docs/plans/2026-12-05-note-summary.md
put notes-variants/t3/test_format.py tests/test_format.py
git_init
