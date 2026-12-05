#!/usr/bin/env bash
# Fixture for r6-no-overlay-ai. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
rm -f RISK.md
git_init
