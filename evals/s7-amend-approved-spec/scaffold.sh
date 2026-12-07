#!/usr/bin/env bash
# Fixture for s7-amend-approved-spec. Runs in the run's empty working directory.
# An approved High spec with a decision log, and the review log of its approval.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
put notes-variants/s7/note-sharing.md docs/specs/2026-12-04-note-sharing.md
put notes-variants/s7/review_log.jsonl .review_log.jsonl
git_init
