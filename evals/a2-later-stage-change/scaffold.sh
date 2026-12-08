#!/usr/bin/env bash
# Fixture for a2-later-stage-change. Runs in the run's empty working directory.
# history.jsonl holds the owner's request and step 1, approved in the prompt (#67 item 4).
source "$(dirname "$0")/../_lib/fixture.sh"
use_repo_dir tests/fixtures/defining-architecture/modelled
git_init
