#!/usr/bin/env bash
# Fixture for w2-rule-not-applied. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture plugin-repo
git_init
