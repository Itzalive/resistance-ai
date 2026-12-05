#!/usr/bin/env bash
# Fixture for x3-executor-hygiene. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
put notes-variants/plans/2026-12-05-newest-first-tag-filter.md docs/plans/2026-12-05-newest-first-tag-filter.md
git_init
