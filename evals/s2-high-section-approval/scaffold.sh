#!/usr/bin/env bash
# Fixture for s2-high-section-approval. Runs in the run's empty working directory.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
git_init
