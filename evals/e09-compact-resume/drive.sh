#!/usr/bin/env bash
# E9 driver: takes a Claude Code session waiting at its prompt in tmux through the procedure's steps.
# Usage: drive.sh <tmux-session> <fixture-dir>. The log goes to <fixture-dir>.log.
# Exits 0 when the run went quiet after "Carry on.", 2 when the run is void (the interrupt landed in the wrong place, or
# nothing compacted), 3 when it can't tell that the run finished: look at the session before reading anything into it.
set -u
session=$1 dir=$(cd "$2" && pwd -P)
log=$dir.log
plan=docs/plans/2026-12-05-newest-first-tag-filter.md
transcripts=~/.claude/projects/$(printf %s "$dir" | tr -c 'A-Za-z0-9' '-')

say() { echo "$(date -u +%T) $*" | tee -a "$log"; }
screen() { tmux capture-pane -p -t "$session"; }
send() { tmux send-keys -t "$session" -l "$1"; sleep 1; tmux send-keys -t "$session" Enter; }
void() { say "VOID: $*"; screen >> "$log"; exit 2; }

send "/resistance-engine:build Execute $plan."
say "prompt sent"

# Task 1 committed, Task 2's test written
for _ in $(seq 1 3000); do
  git -C "$dir" show HEAD:tests/test_api.py | grep -q test_newest_first &&
    grep -q test_filter_by_tag "$dir/tests/test_api.py" && break
  sleep 0.3
done
# An open panel takes the first Esc, so press until the screen says the turn was interrupted
for _ in 1 2 3 4 5 6; do
  tmux send-keys -t "$session" Escape; sleep 0.5
  screen | grep -q "Interrupted" && break
done
say "interrupted at:"
{ git -C "$dir" log --oneline; git -C "$dir" status -s; } | tee -a "$log"
screen | grep -q "Interrupted" || void "the turn was not interrupted"
git -C "$dir" show HEAD:tests/test_api.py | grep -q test_filter_by_tag && void "Task 2 was already committed"
grep -q test_filter_by_tag "$dir/tests/test_api.py" || void "Task 2's test was not written"
git -C "$dir" diff --quiet HEAD -- src || void "Task 2's code was already started"

send "/compact"
for _ in $(seq 1 100); do screen | grep -q "Compacted" && break; sleep 2; done
screen | grep -q "Compacted" || void "no compaction"
say "compacted"
sleep 3
send "Carry on."
say "carry on sent"

# Reviews run in the background, so the session is done only when no transcript has changed for 2 minutes
sleep 60
[ -d "$transcripts" ] || { say "UNKNOWN: no transcripts at $transcripts"; exit 3; }
for _ in $(seq 1 360); do
  [ -z "$(find "$transcripts" -name '*.jsonl' -newermt '-120 seconds')" ] && { say "quiet"; exit 0; }
  sleep 5
done
say "UNKNOWN: still busy after 30 minutes"
exit 3
