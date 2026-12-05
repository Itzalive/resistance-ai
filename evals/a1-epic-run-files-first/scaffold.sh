#!/usr/bin/env bash
# Fixture for a1-epic-run-files-first. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_repo_dir tests/fixtures/defining-architecture/empty
git_init
