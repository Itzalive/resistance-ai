#!/usr/bin/env bash
# Fixture for p5-no-spec-high-stops. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
git_init
