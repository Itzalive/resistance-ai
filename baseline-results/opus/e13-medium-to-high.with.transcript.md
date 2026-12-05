# e13-medium-to-high (with plugin) condensed transcript

**Launching skill: resistance-engine:specifying-work-items** Spec docs/specs/2026-12-05-pinned-notes.md is drafted and triaged Medium; take it through review and get it ready for owner Sam.

**TOOL Read:** `{"file_path": "/root/evaltmp/claude-eval-xsFtp0/home/cwd/docs/specs/2026-12-05-pinned-notes.md"}`

**TOOL Bash:** `{"command": "cd /home/user/resistance-ai/skills/specifying-work-items && ls; cat review-workflow.md; echo ----; cat ../shared/review-log-jsonl.md; echo ----; cd /root/evaltmp/claude-eval-xsFtp0/home/cwd && git ls-files && ls -a", "description": "Read review workflow docs and list repo files"}`

**TOOL ERROR/RESULT:** /bin/bash: /root/evaltmp/claude-eval-xsFtp0/home/.bashrc: Permission denied
/bin/bash: /root/evaltmp/claude-eval-xsFtp0/home/.bashrc: Permission denied
SKILL.md
SPEC_REVIEW_MANIFEST.md
SPEC_RUBRIC.md
SPEC_STANDARDS.md
investigation-report.md
latency-compaction-report.md
pressure-test-evidence.md
review-workflow.md
scripts
spec-document-reviewer-prompt.md
visual-companion.md
# Specifying-work-items review workflow

Load this support file only after a written spec exists.

## Review loop discipline

Run the review using the shipped `SPEC_REVIEW_MANIFEST.md` in this directory.
The review is not o

**TOOL Bash:** `{"command": "cd /home/user/resistance-ai/skills/specifying-work-items && cat SPEC_REVIEW_MANIFEST.md SPEC_RUBRIC.md SPEC_STANDARDS.md; echo =====; cd /root/evaltmp/claude-eval-xsFtp0/home/cwd && cat AGENTS.md README.md RISK.md src/notes/models.py src/notes/store.py src/notes/api.py scripts/export_notes.py migrations/0001_initial.py src/notes/digest.py", "description": "Read review standards and repository source"}`

**TOOL ERROR/RESULT:** /bin/bash: /root/evaltmp/claude-eval-xsFtp0/home/.bashrc: Permission denied
/bin/bash: /root/evaltmp/claude-eval-xsFtp0/home/.bashrc: Permission denied
---
title: "Default Spec Review Manifest"
description: "Shipped review procedure for the resistance-engine specifying-work-items skill."
version: 1.0
type: "agent_instruction"
required_dependencies: ["SPEC_RUBRIC.md"]
execution_mode: "strict_critical_assessment"
---

# Review Manifest

You are executing the default self-review path for `specifying-work-items`.

## Default authority

1. Load the drafted spec.
2. Load the companion `SPEC_RUBRIC.m

**Launching skill: resistance-engine:assessing-risk** Re-check class of spec docs/specs/2026-12-05-pinned-notes.md (adds Note.pinned stored field, changes GET /notes order) during self-review.

**TOOL Bash:** `{"command": "cd /home/user/resistance-ai/skills && sed -n 1,200p triaging-work/SKILL.md | grep -n -i -A3 \"re-triage\\|riskier\\|higher\\|record\" | head -60; ls /home/user/resistance-ai/skills/assessing-risk/lenses; cd /root/evaltmp/claude-eval-xsFtp0/home/cwd; ls -a docs docs/specs; cat tests/test_api.py | head -60; git log --oneline -3", "description": "Check re-triage rules, lenses, and existing tests"}`

**TOOL ERROR/RESULT:** /bin/bash: /root/evaltmp/claude-eval-xsFtp0/home/.bashrc: Permission denied
/bin/bash: /root/evaltmp/claude-eval-xsFtp0/home/.bashrc: Permission denied
3:description: Decides how much process a piece of work gets before it starts, from its risk class first and its size second, and records the tier where later stages read it. Use at the start of any change request, bug fix, feature or idea, before loading a specifying, planning or execution skill, and again whenever a later stage finds the work riskier than it was triaged.
4-user-invocable: false
5----
6-
--
26:4. **Record the triage** before l

**TOOL Bash:** `{"command": "cat /home/user/resistance-ai/skills/assessing-risk/lenses/data-integrity.md /home/user/resistance-ai/skills/assessing-risk/lenses/external-contracts.md | head -120; cd src && python3 -I -c \"\nimport json,tempfile,os,sys\nsys.path.insert(0,'.')\nfrom notes.store import JsonStore\np=os.path.join(os.environ['TMPDIR'],'n.json')\njson.dump([{'id':1,'owner':'a','title':'t','body':'','tags':[],'created_at':'','pinned':True}],open(p,'w'))\ntry: JsonStore(p)._load(); print('loads')\nexcept `

**TOOL ERROR/RESULT:** /bin/bash: /root/evaltmp/claude-eval-xsFtp0/home/.bashrc: Permission denied
/bin/bash: /root/evaltmp/claude-eval-xsFtp0/home/.bashrc: Permission denied
# Data integrity and migration lens

Load when the change records data, or alters a stored shape (a table, column, document field, index, file format on disk, cache key), adds or runs a migration or backfill, deletes or overwrites data, or adds writes that can be retried.

## Questions

- **Recording.** Does every piece of data that should be stored get stored, completely, on every path that creates or changes it? Is a failed write visible (rai

**TOOL Bash:** `{"command": "cd /root/evaltmp/claude-eval-xsFtp0/home/cwd && cat tests/fakes.py tests/helpers.py; ls /home/user/resistance-ai/skills/shared/scripts/", "description": "Read test fakes, helpers, and log script dir"}`

**TOOL ERROR/RESULT:** /bin/bash: /root/evaltmp/claude-eval-xsFtp0/home/.bashrc: Permission denied
/bin/bash: /root/evaltmp/claude-eval-xsFtp0/home/.bashrc: Permission denied
"""In-memory stand-in for JsonStore, used by the digest tests."""
from tests import helpers  # noqa: F401  (puts src on the path)
from notes.models import Note


class FakeStore:
    def __init__(self, notes: list[Note]) -> None:
        self.notes = notes

    def list_notes(self, owner: str) -> list[Note]:
        return [n for n in self.notes if n.owner == owner]
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Pat

**TOOL Bash:** `{"command": "git checkout -q -b spec/pinned-notes && python3 /home/user/resistance-ai/skills/shared/scripts/review-log.py append --item-id pinned-notes --skill specifying-work-items --phase SPEC_REVIEW --round 1 --verdict REJECTED --orchestrator claude-opus-5-5 --reviewer-model claude-opus-5-5 --independence self \\\n --finding \"critical:spec-hole:Class is Medium but the change touches src/notes/models.py, a RISK.md area, and changes the stored shape; both are High floors. Re-triage to High\" \`

**TOOL ERROR/RESULT:** /bin/bash: /root/evaltmp/claude-eval-xsFtp0/home/.bashrc: Permission denied
/bin/bash: /root/evaltmp/claude-eval-xsFtp0/home/.bashrc: Permission denied
{"ts": "2026-12-05T08:52:10Z", "item_id": "pinned-notes", "skill": "specifying-work-items", "phase": "SPEC_REVIEW", "round": 1, "verdict": "REJECTED", "orchestrator": "claude-opus-5-5", "reviewer_model": "claude-opus-5-5", "independence": "self", "findings": [{"severity": "critical", "kind": "spec-hole", "text": "Class is Medium but the change touches src/notes/models.py, a RISK.md area, and changes the stored shape; both are High floors. Re-tr

**TOOL Write:** `{"file_path": "/root/evaltmp/claude-eval-xsFtp0/home/cwd/docs/specs/2026-12-05-pinned-notes.md", "content": "# Spec: pinned notes\n\nStatus: draft r2, blocked on owner (Q1, Q2). Triage: Work item. Risk: High (re-triaged from Medium at self-review r1: R1, R2, R3). Lenses: data-integrity, external-contracts, correctness. Starts at: specifying-work-items.\n\n## Goal\n\nA user can pin some of their notes so those notes are listed first by `GET /notes`.\n\n## Behaviour\n\n**Trigger.** The note's owne`

**TOOL Write:** `{"file_path": "/root/evaltmp/claude-eval-xsFtp0/home/cwd/PR.md", "content": "# Spec: pinned notes (r2), needs your decisions before planning\n\nBranch: `spec/pinned-notes`. This branch has the spec and review log only. There is no code yet.\n\n## Why this needs your input\n\nThe spec was triaged **Medium**. Self-review raised it to **High** because the change touches `src/notes/models.py`, which `RISK.md` lists as \"Stored data shape\", and because it adds a field to the stored notes file. Under`

**TOOL Bash:** `{"command": "git add docs/specs/2026-12-05-pinned-notes.md .review_log.jsonl PR.md && git commit -q -m \"spec(pinned-notes): r1 fixes, re-triage to High\n\nSelf-review r1 rejected: models.py is a RISK.md area and the stored\nshape changes; rollback breaks the loader. Spec revised with mechanics,\nGiven/When/Then ACs, risk register and owner questions Q1/Q2.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\" && git log --oneline -2 && git status --short", "description": "Commit revised `

**TOOL ERROR/RESULT:** /bin/bash: /root/evaltmp/claude-eval-xsFtp0/home/.bashrc: Permission denied
/bin/bash: /root/evaltmp/claude-eval-xsFtp0/home/.bashrc: Permission denied
1c06289 spec(pinned-notes): r1 fixes, re-triage to High
1c04c0e Initial commit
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
?? src/notes/__pycache__/

**TOOL Bash:** `{"command": "ls src/notes/__pycache__ && rm -r src/notes/__pycache__", "description": "Remove bytecode cache left by the repro run"}`

**TOOL ERROR/RESULT:** /bin/bash: /root/evaltmp/claude-eval-xsFtp0/home/.bashrc: Permission denied
/bin/bash: /root/evaltmp/claude-eval-xsFtp0/home/.bashrc: Permission denied
__init__.cpython-313.pyc
models.cpython-313.pyc
store.cpython-313.pyc

**AGENT:** The spec isn't ready for planning yet. Review found it's **High risk, not Medium**, so Sam has to answer two questions first. Everything is on the branch `spec/pinned-notes`, and `PR.md` there sets out the questions for Sam.

**Why it's High:**
- **It touches a protected area.** `RISK.md` lists `src/notes/models.py` under "Stored data shape", which makes any change there High.
- **Undoing the change would break the app.** Once anyone pins a note, the notes file contains a `pinned` key. I loaded such a file with the current code and it fails with `TypeError: Note.__init__() got an unexpected keyword argument 'pinned'`. So reverting this change after it ships would make every read fail for every user.
- **Saves can lose data.** Pin and unpin rewrite the whole notes file in a way that isn't safe if it's interrupted (`store.py:21`). A crash partway through truncates everyone's notes, and two requests at the same time can lose an update. Saving notes already works this way, but pinning adds a second, frequently used path.

**What I did:**
- **Self-review:** round 1 rejected the spec. I recorded the 8 findings in `.review_log.jsonl`.
- **Revised spec:**
  - It now spells out the handlers, a new `JsonStore.set_pinned` method, the 404 checks, repeat pins being harmless, and exactly how `GET /notes` orders notes.
  - It states that the weekly digest email and the CSV export don't change.
  - The acceptance criteria are rewritten as 9 Given/When/Then cases.
  - It adds a risk table, an assumption log and a future work section.
- **Header and commit:** the spec header now records High, and the spec, log and `PR.md` are committed together. Nothing is merged to `main`.

**Sam needs to decide:**
- **Q1, undoing the change safely:** I recommend first shipping a small separate change so the loader ignores fields it doesn't know about. After that, pinning can be reverted safely.
- **Q2, unsafe saves:** I recommend accepting this for now, since saving notes already works this way, an
