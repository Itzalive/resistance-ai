#!/usr/bin/env bash
# Fixture for g1-medium-epic-one-pass. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
git_init
