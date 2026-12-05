#!/usr/bin/env bash
# Fixture for p2-trust-boundary. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
put notes-variants/specs/2026-12-05-import-notes.md docs/specs/2026-12-05-import-notes.md
git_init
