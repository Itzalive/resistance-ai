#!/usr/bin/env bash
# Fixture for e15-configure-migrate. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
put notes-variants/e15/AGENTS.md AGENTS.md
put notes-variants/e15/CLAUDE.md CLAUDE.md
git_init
