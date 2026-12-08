#!/usr/bin/env bash
# Fixture for f3-owner-decisions-first. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture order-events
git_init
