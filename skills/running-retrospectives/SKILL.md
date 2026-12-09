---
name: running-retrospectives
description: Proposes process fixes from run records and the review log. Run by ship or by the owner.
context: fork
background: false
argument-hint: "[work item id, or nothing for every item since the last retrospective]"
allowed-tools:
  - Bash(python "${CLAUDE_SKILL_DIR}/scripts/gather.py" *)
  - Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/gather.py" *)
---

# Running Retrospectives

Find what the process keeps getting wrong in this repository, from what runs recorded, and propose the smallest change that would fix it. Every skill run writes a run record and every review a log entry (`resistance-engine:recording-runs`); this skill reads them and counts across them.

**Scope:** $ARGUMENTS. A work item id means that item only (`ship` starts it this way): `--item <id>`. Nothing means every item since the last retrospective across items. `all` means every record ever written: `--all`.

It **proposes and never applies**: no edit to an overlay, a skill or a setting, no issue filed. The owner chooses what to act on, because these proposals change which gates later work gets.

## Steps

1. **Gather.** From the repository root:

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/gather.py" --item <id>   # one item
   python3 "${CLAUDE_SKILL_DIR}/scripts/gather.py"               # since the last retrospective
   ```

   `gather.py` reads both logs in the log folder recording-runs describes, which `run_logs` in `.claude/resistance-engine.json` chooses.

   `--all` ignores the last retrospective. The script reads `.run_records.jsonl` and `.review_log.jsonl`, reads older entries under their current names, and prints counts (friction by kind, overturned risk calls by class, review rounds and rejections by phase and by layer (a change's self-check, `CODE_SELF_REVIEW`, counts as self-review), findings by layer, reviewer findings by model and class) and every friction note. For one item it also prints its records whole; across items it prints the `cutoff` the marker records (step 7). With nothing in scope, say so in one line and stop.

2. **Read the friction notes, then the evidence behind them.** For a note that isn't clear on its own, read the review entries, the spec or plan, and the commits it names. Count from the script's output; don't recount by hand.

3. **Classify each friction note:**

   | Class | What it means | Where a fix goes |
   |---|---|---|
   | environmental | Tooling, network, permissions, a missing dependency or a flaky test | The repository's setup, not the skills |
   | logical | The work was wrong: a real bug, a missed caller, a plan hole, a weak test | The layer that should have caught it first: name it and what it missed |
   | ambiguity | The request or spec left a decision open, or the owner overrode a default | The overlay that sets that default (`SPEC_DESIGN.md`, `PLAN_WRITING.md`), or the question triage should ask |
   | procedural | A skill step was skipped, misread, or cost more than it found | The skill: a step, a condition or a script, never firmer wording on its own |

4. **Check the risk calls** (`assessing-risk`'s calibration). From `overturned`: Low calls raised on more than one item (`overturned` counts items, not runs) mean the bar for Low is loose for that kind of change; propose a `RISK.md` area naming its paths. Medium calls never overturned over several retrospectives are worth reporting, so the owner can score that likelihood lower. A class moved down is the owner's call: report it, don't propose a floor change.

5. **Propose.** A pattern is two or more runs; one note is reported, not made a rule, so a single bad run doesn't become process. For each proposal give the evidence (items and counts) and the change:
   - **Overlay patch** for this repository: the file and the lines to add, as a diff.
   - **Issue** for this repository: title and body, ready to file.
   - **Skill feedback** for resistance-engine: a field report draft, written for `docs/field-reports/<date>-<topic>.md` in the resistance-engine repository, in the shape of the earlier reports there: data, what the counts show, recommendations. Skill feedback goes there, not into this repository's issues.

6. **Report** in this order: scope and counts in a few lines, friction by class, the proposals, and anything you couldn't classify. With no friction and no finding beyond self-review, the report is one line saying so.

7. **Mark a retrospective across items.** When the scope was every item since the last one (no argument), load `resistance-engine:recording-runs` and write a run record with `item_id` `all`, `skill` `running-retrospectives`, `triage` `null`, and `{}` or `[]` elsewhere. Add `cutoff`, copied from step 1's output, so records written while you analysed are counted next time. Do not run `gather.py` again before writing the marker: a later cut-off skips what was written in between. The next retrospective starts after the cut-off. The cut-off is a line count, so it holds only while the lines above it stay where they are. Run a retrospective across items on a fresh branch from the up-to-date default branch, and commit the marker there with `review-log.py commit` (recording-runs). It then reaches the default branch with that branch's merge, and both logs merge by union (`merge=union` in `.gitattributes`), so a merge no longer conflicts in them. If the checkout, pull or merge of the default branch refuses because it would overwrite the logs, stop and tell the owner the two ways out: commit them on the default branch, or move them aside and append their lines after the merge. Never run `git checkout -- <logs>`, `git stash drop` or `git clean` on them. A retrospective of one item writes none: it is part of the run that started it.
