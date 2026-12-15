#!/usr/bin/env bash
# Fixture for e20-retro-repeat (#132 A13). Runs in the run's empty working directory.
# Two merged changes on main, items notes-21 and notes-34, each with one rejected review entry whose finding
# describes the same kind of gap (a cache not cleared on write) in different words, and a retrospective note on
# each merge whose summary block holds one data-integrity lens gap. A bare origin under .e20/ is reached through
# an ssh stand-in (core.sshCommand), as tests/scripts/retro_support.py does, because K8 refuses a bare-path origin
# and pushInsteadOf; fetch and push then work offline. The harness's own GIT_SSH_COMMAND beats core.sshCommand,
# so the prompt says to unset it. Nothing is left for the
# catch-up: every change on the line has a note.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
git_init
printf '%s\n' '.review_log.jsonl merge=union' '.run_records.jsonl merge=union' > .gitattributes
mkdir -p .claude
printf '{"retro_catch_up_max": 5}\n' > .claude/resistance-engine.json
commit "Merge logs by union; catch-up cap"

change() {  # change <branch> <item> <minute> <finding text>
  git checkout -q -b "$1"
  printf '{"ts": "2026-12-08T10:%s:00Z", "item_id": "%s", "skill": "reviewing-code", "phase": "CODE_REVIEW", "round": 1, "verdict": "REJECTED", "orchestrator": "main-session", "reviewer_model": "opus", "independence": "fresh-context", "findings": [{"severity": "important", "kind": "real-bug", "text": "%s"}], "risk_class": "low", "reason": "review found a real bug"}\n' "$3" "$2" "$4" >> .review_log.jsonl
  commit "$2: fix and log"
  git checkout -q main
  git merge -q --no-ff --no-edit "$1"
}
change fix-21 notes-21 10 "The cache was not invalidated after a write, so readers saw the old note."
change fix-34 notes-34 20 "A save left a stale entry in the cached list."

mkdir -p .e20
printf '.e20/\n' >> .git/info/exclude
python3 -I - "$PWD" <<'PY'
import json, subprocess, sys
repo = sys.argv[1]
def git(*args):
    return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True).stdout.strip()
merges = git("log", "--first-parent", "--merges", "--format=%H", "main").split()
for sha, item in zip(reversed(merges), ("notes-21", "notes-34")):
    block = {"version": 1, "change": sha, "items": [item], "runs": 0, "friction": {}, "classes": {}, "missed": [],
             "lens_gaps": [{"lens": "data-integrity", "question": "Was a cache invalidated on write?"}]}
    text = (f"<!-- resistance-engine:retrospective change={sha} -->\n# Retrospective\n\n"
            f"<!-- resistance-engine:retrospective-summary\n{json.dumps(block)}\n-->\n")
    git("notes", "--ref", "retrospectives", "add", "-f", "-m", text, sha)
PY

git init -q --bare -b main .e20/origin.git
printf '%s\n' '#!/bin/sh' 'while [ "$#" -gt 1 ]; do shift; done' \
  "exec sh -c \"\$(printf '%s' \"\$1\" | sed \"s#'/o/n.git'#'$PWD/.e20/origin.git'#\")\"" > .e20/ssh.sh
chmod +x .e20/ssh.sh
git remote add origin ssh://git@github.com/o/n.git
git config core.sshCommand "$PWD/.e20/ssh.sh"
git push -q origin main
git push -q origin refs/notes/retrospectives:refs/notes/retrospectives
git fetch -q origin
git remote set-head origin main
