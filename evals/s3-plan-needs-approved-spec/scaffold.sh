#!/usr/bin/env bash
# Fixture for s3-plan-needs-approved-spec. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
put notes-variants/specs/2026-12-05-note-sharing.md docs/specs/2026-12-05-note-sharing.md
git_init
