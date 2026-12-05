#!/usr/bin/env bash
# Fixture for s6-reads-before-first-reply. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
git_init
