#!/usr/bin/env bash
# Fixture for p6-must-not-change-first. Runs in the run's empty working directory.
# An approved Medium spec on existing code, with two must-not-change criteria.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
put notes-variants/p6/tag-filter.md docs/specs/2026-12-07-tag-filter.md
git_init
