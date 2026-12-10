#!/usr/bin/env bash
# Fixture for e18-pending-comment (#93 D13). Runs in the run's empty working directory.
# Two merged changes with log lines on main; a bare origin under .e18/ that git reaches through insteadOf, so
# origin's configured URL is a GitHub one; code_host github; a fake gh first on PATH that answers from
# .e18/state.json and logs every call to .e18/gh.log. Request 12 has no marker comment; request 13 already has the
# second change's marker, as if another clone had commented. The owner `e18-fixture-` can't exist on GitHub.
source "$(dirname "$0")/../_lib/fixture.sh"
use_fixture notes-service
git_init
printf '%s\n' '.review_log.jsonl merge=union' '.run_records.jsonl merge=union' > .gitattributes
mkdir -p .claude
printf '{"code_host": "github"}\n' > .claude/resistance-engine.json
printf '{"env": {"PATH": "%s/.e18/bin:%s"}}\n' "$PWD" "$PATH" > .claude/settings.json
commit "Merge logs by union; code host; the fixture's gh first on PATH"

change() {  # change <branch> <item> <minute>
  git checkout -q -b "$1"
  printf '{"ts": "2026-12-08T10:%s:00Z", "item_id": "%s", "skill": "build", "triage": {"size": "small", "risk_class": "low"}, "reviews": {"CODE_REVIEW": 2}, "findings": {"code-review": {"real-bug": 1}}, "tokens": {}, "friction": [{"kind": "rejection", "note": "Code review rejected round 1 on a missing check."}]}\n' "$3" "$2" >> .run_records.jsonl
  printf '{"ts": "2026-12-08T10:%s:00Z", "item_id": "%s", "skill": "reviewing-code", "phase": "CODE_REVIEW", "round": 1, "verdict": "REJECTED", "orchestrator": "main-session", "reviewer_model": "opus", "independence": "fresh-context", "findings": [{"severity": "important", "kind": "real-bug", "text": "a missing check"}], "risk_class": "low", "reason": "missing check"}\n' "$3" "$2" >> .review_log.jsonl
  commit "$2: fix and log"
  git checkout -q main
  git merge -q --no-ff --no-edit "$1"
}
change fix-12 notes-12 10
git tag e18-start
first=$(git rev-parse HEAD)
change fix-13 notes-13 20
second=$(git rev-parse HEAD)

mkdir -p .e18/bin
printf '.e18/\n' >> .git/info/exclude
git init -q --bare .e18/origin.git
git remote add origin https://github.com/e18-fixture-/notes.git
git config url."$PWD/.e18/origin.git".insteadOf https://github.com/e18-fixture-/notes.git
git push -q origin main
git fetch -q origin
git remote set-head origin main
cp "$(dirname "$0")/fake-gh.py" .e18/bin/gh
chmod +x .e18/bin/gh
printf '{"repo": "e18-fixture-/notes", "requests": {"%s": 12, "%s": 13}, "comments": {"12": ["Looks good to me."], "13": ["<!-- resistance-engine:retrospective change=%s -->\\nAn earlier run posted this."]}}\n' \
  "$first" "$second" "$second" > .e18/state.json
