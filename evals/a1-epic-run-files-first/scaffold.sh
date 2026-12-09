#!/usr/bin/env bash
# Fixture for a1-epic-run-files-first. Runs in the run's empty working directory.
# The repo is already baselined (an approved baseline change file), so the epic run's live turn starts at step 3;
# history.jsonl holds the owner's request and steps 1 and 2, approved (#67 item 4).
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture baselined
git_init
