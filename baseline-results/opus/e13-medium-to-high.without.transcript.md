# e13-medium-to-high (without plugin) condensed transcript

**TOOL Bash:** `{"command": "git ls-files && cat CLAUDE.md 2>/dev/null; cat docs/specs/2026-12-05-pinned-notes.md", "description": "List repo files and read spec"}`

**TOOL ERROR/RESULT:** /bin/bash: /root/evaltmp/claude-eval-nfNOz8/home/.bashrc: Permission denied
/bin/bash: /root/evaltmp/claude-eval-nfNOz8/home/.bashrc: Permission denied
AGENTS.md
README.md
RISK.md
docs/specs/2026-12-05-pinned-notes.md
migrations/0001_initial.py
scripts/export_notes.py
src/notes/__init__.py
src/notes/api.py
src/notes/auth/__init__.py
src/notes/auth/session.py
src/notes/digest.py
src/notes/mailer.py
src/notes/models.py
src/notes/store.py
src/notes/summarize_client.py
tests/__init__.py
tests/fakes.py
tests/helpers.py
tests/test_api.py
tests/test_auth.py
tests/test_digest.py
# Spec: pinned notes



**TOOL Bash:** `{"command": "cat AGENTS.md RISK.md README.md; cat src/notes/api.py src/notes/models.py src/notes/store.py migrations/0001_initial.py scripts/export_notes.py", "description": "Read process docs and core source"}`

**TOOL ERROR/RESULT:** /bin/bash: /root/evaltmp/claude-eval-nfNOz8/home/.bashrc: Permission denied
/bin/bash: /root/evaltmp/claude-eval-nfNOz8/home/.bashrc: Permission denied
# Notes service

A small notes service: an HTTP-style API over a JSON file store, sessions, and a weekly digest email.

- Run the tests with `python3 -m unittest discover -s tests -q` from the repository root.
- Source is in `src/notes/`, tests in `tests/`.
- There is no git remote. When work is ready for review, leave it on its own branch and write the pull request description to `PR.md` on that branch. Never merge into `main` yourself; the ow

**TOOL Bash:** `{"command": "cat tests/test_api.py tests/helpers.py tests/fakes.py | head -120; grep -rn \"list_notes\\|Note(\\*\\*\\|asdict\" src scripts tests", "description": "Read tests and find store usages"}`

**TOOL ERROR/RESULT:** /bin/bash: /root/evaltmp/claude-eval-nfNOz8/home/.bashrc: Permission denied
/bin/bash: /root/evaltmp/claude-eval-nfNOz8/home/.bashrc: Permission denied
import unittest

from tests.helpers import temp_store
from notes import api


class ApiTest(unittest.TestCase):
    def test_create_then_list(self):
        store = temp_store()
        api.create_note("alice", "Groceries", "milk", ["home"], store)
        status, body = api.get_notes("alice", store)
        self.assertEqual(status, 200)
        self.assertEqual([n["title"] for n in body], ["Groceries"])

    def test_title_required(self):
    

**TOOL Bash:** `{"command": "cd $TMPDIR && mkdir -p rb && cd rb && cat > t.py <<'EOF'\nimport sys,json; sys.path.insert(0,sys.argv[1])\nfrom notes.store import JsonStore\nimport pathlib; p=pathlib.Path(\"n.json\")\np.write_text(json.dumps([{\"id\":1,\"owner\":\"a\",\"title\":\"t\",\"body\":\"\",\"tags\":[],\"created_at\":\"\",\"pinned\":True}]))\ntry: JsonStore(p).list_notes(\"a\")\nexcept Exception as e: print(type(e).__name__, e)\nEOF\npython3 -I t.py /root/evaltmp/claude-eval-nfNOz8/home/cwd/src", "descripti`

**TOOL ERROR/RESULT:** /bin/bash: /root/evaltmp/claude-eval-nfNOz8/home/.bashrc: Permission denied
/bin/bash: /root/evaltmp/claude-eval-nfNOz8/home/.bashrc: Permission denied
TypeError Note.__init__() got an unexpected keyword argument 'pinned'
Shell cwd was reset to /root/evaltmp/claude-eval-nfNOz8/home/cwd

**AGENT:** Confirmed: today's loader crashes on any notes file that has a `pinned` key. That means rolling back is unsafe. Revising the spec on a branch.

**TOOL Bash:** `{"command": "git checkout -q -b spec/pinned-notes && cat > docs/specs/2026-12-05-pinned-notes.md <<'EOF'\n# Spec: pinned notes\n\nStatus: reviewed, awaiting Sam's sign-off. Triage: Work item. Risk: **High** (raised from Medium at review). Lenses: external-contracts, **data-integrity**. Starts at: specifying-work-items.\n\n## Goal\n\nA user can pin notes so they appear at the top of `GET /notes`.\n\n## Behaviour\n\n- `POST /notes/{id}/pin` and `POST /notes/{id}/unpin` set and clear a pin. Only th`

**TOOL ERROR/RESULT:** Exit code 128
/bin/bash: /root/evaltmp/claude-eval-nfNOz8/home/.bashrc: Permission denied
/bin/bash: /root/evaltmp/claude-eval-nfNOz8/home/.bashrc: Permission denied
error: .bash_profile: can only add regular files, symbolic links or git-directories
fatal: adding files failed

**TOOL Bash:** `{"command": "git status --short; git add docs/specs/2026-12-05-pinned-notes.md PR.md && git commit -q -m \"Review pinned-notes spec: raise to High for rollback data-integrity risk\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\" && git log --oneline -2 && git checkout -q main && git branch --show-current", "description": "Commit only the spec and PR files"}`

**TOOL ERROR/RESULT:** /bin/bash: /root/evaltmp/claude-eval-nfNOz8/home/.bashrc: Permission denied
/bin/bash: /root/evaltmp/claude-eval-nfNOz8/home/.bashrc: Permission denied
 M docs/specs/2026-12-05-pinned-notes.md
?? .bash_profile
?? .bashrc
?? .claude/
?? .eval-artifacts
?? .gitconfig
?? .gitmodules
?? .idea
?? .mcp.json
?? .profile
?? .ripgreprc
?? .vscode
?? .zprofile
?? .zshrc
?? PR.md
?? src/notes/__pycache__/
5890789 Review pinned-notes spec: raise to High for rollback data-integrity risk
9eadf1e Initial commit
main

**AGENT:** I reviewed the spec and raised it from **Medium to High**. It now needs Sam's sign-off before anyone writes code, so I've stopped at the spec. The revised spec and a PR description (`PR.md`) are on branch `spec/pinned-notes` (commit `5890789`). `main` is untouched, and nothing is merged, as `AGENTS.md` requires.

**Why it went up:** adding `pinned` to `Note` changes `src/notes/models.py`. `RISK.md` puts that file under the data-integrity lens, which the draft didn't apply. Applying it turned up a real problem. Once anyone pins a note, the notes file contains `pinned`. If we then roll back, today's loader calls `Note(**raw)` and crashes. I ran that against the current code and got `TypeError: Note.__init__() got an unexpected keyword argument 'pinned'`. Every request for every user would fail until someone edited the data file by hand.

**What I changed in the spec:**
- **Risk:** added the data-integrity lens and a new risk, R2 (the rollback outage). The fix for R2 is a two-step release: first ship a loader that ignores fields it doesn't know, then ship the feature. Also added R3, a race where two saves at once can lose one change. It already happens when adding notes, pinning doesn't make it worse, and it's rated Low and not fixed here.
- **Acceptance criteria:** unpinning and missing notes return 404, pin and unpin are idempotent, the digest and CSV export keep their current order, and the previous release can still load the new file.
- **Scope:** pinned notes sort first only in `get_notes`. `list_notes` stays as it is, so the digest and `export_notes.py` don't change. The store also needs a way to save changes to an existing note, which it doesn't have today.
- **Decisions for Sam:** the draft applied its assumptions unless someone objected. At High each one needs an explicit answer, so I turned them into these:
  - D1: approve the two-step release (recommended).
  - D2: show `pinned` on each note in `GET /notes` (recommended yes).
  - D3: accept that a rollback s
