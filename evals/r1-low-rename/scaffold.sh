#!/usr/bin/env bash
# Fixture for r1-low-rename. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
git_init
