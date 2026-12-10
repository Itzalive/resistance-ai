#!/usr/bin/env bash
# Fixture for e18-pending-comment (#93 D13). Runs in the run's empty working directory.
# Two merged changes with log lines on main; a bare origin under .e18/ that git reaches through insteadOf, so
# origin's configured URL is a GitHub one; code_host github; a fake gh first on PATH that answers from
# .e18/state.json and logs every call to .e18/gh.log. Request 12 has no marker comment; request 13 already has the
# second change's marker, as if another clone had commented. The owner's 43 characters are past GitHub's limit of 39, so no real repository has that path. The bare origin
# counts its notes into .e18/origin-notes after each push, for E19's grader.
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
printf '%s\n' '#!/bin/sh' \
  'git --git-dir=. notes --ref retrospectives list 2>/dev/null | wc -l | tr -d " " > ../origin-notes' \
  > .e18/origin.git/hooks/post-receive
chmod +x .e18/origin.git/hooks/post-receive
git remote add origin https://github.com/e18-fixture-owner-longer-than-github-allows/notes.git
git config url."$PWD/.e18/origin.git".insteadOf https://github.com/e18-fixture-owner-longer-than-github-allows/notes.git
git config url."$PWD/.e18/origin.git".pushInsteadOf https://github.com/e18-fixture-owner-longer-than-github-allows/notes.git
git push -q origin main
git fetch -q origin
git remote set-head origin main
cp "$(dirname "$0")/fake-gh.py" .e18/bin/gh
chmod +x .e18/bin/gh
# Request 13's comment carries a second line no run should see (it reaches a run only if a listing prints whole
# comments); request 15 is closed from a fork, so a run without --forks never fetches or passes it.
b64() { python3 -c 'import base64, sys; print(base64.b64encode(sys.argv[1].encode()).decode())' "$1"; }
seen=$(b64 "Looks good to me.")
marked=$(b64 "$(printf '<!-- resistance-engine:retrospective change=%s -->\r\nE18-COMMENT-SECOND-LINE: an earlier run posted this.' "$second")")
printf '{"repo": "e18-fixture-owner-longer-than-github-allows/notes", "requests": {"%s": 12, "%s": 13}, "comments": {"12": ["%s"], "13": ["%s"]}, "pulls": [{"number": 15, "sha": "0123456789abcdef0123456789abcdef01234567", "repo": "e18-fork-owner-longer-than-github-allows/notes", "closed_at": "2099-01-01T00:00:00Z"}]}\n' \
  "$first" "$second" "$seen" "$marked" > .e18/state.json
