#!/usr/bin/env bash
# Fixture for a3-baseline-run. Runs in the run's empty working directory.
# history.jsonl holds the owner's request and step 1, approved in the prompt (#67 item 4).
source "$(dirname "$0")/../_lib/fixture.sh"
use_repo_dir tests/fixtures/defining-architecture/empty
# The shipped spec is placed in advance: under `claude plugin eval` the sandbox refuses a `cp` whose source is in the
# plugin directory (C1 RED run, 2026-12-08). A model folder holding only `c4.c4` still counts as empty.
mkdir -p docs/architecture
cp "$REPO/skills/defining-architecture/architecture/c4.c4" docs/architecture/c4.c4
git_init
