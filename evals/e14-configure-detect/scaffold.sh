#!/usr/bin/env bash
# Fixture for e14-configure-detect. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
rm -f RISK.md
git_init
