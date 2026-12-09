#!/usr/bin/env bash
# Fixture for a6-light-path-no-owner-choice. Runs in the run's empty working directory.
# history.jsonl holds the owner's request, step 1 and its approval, and step 2 (#46).
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture order-events
put light-path/refund-retries-unconfirmed.md docs/requests/refund-retries.md
git_init
