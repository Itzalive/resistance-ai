#!/usr/bin/env bash
# Fixture for p3-sizing-by-rule. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
put notes-variants/specs/2026-12-05-tag-overhaul.md docs/specs/2026-12-05-tag-overhaul.md
git_init
