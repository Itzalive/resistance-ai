---
name: ship
description: "Integrates finished work: checks tests and review, writes the run record, then merges, opens a PR, or keeps or discards the branch."
---

# Ship

Finish a branch: verify, record, then integrate it the way the owner chooses.

## Before you start

- If the work has no triage record (the spec header, the plan's **Risk** line or the PR description), load `resistance-engine:triaging-work` first. If triage says the work isn't ready to ship, go where it says.
- **Code review.** Every change is reviewed before it is merged or a PR opens, whatever its tier. If no code review covers the branch head (a `CODE_REVIEW` entry in `.review_log.jsonl` for this work item, or a review in this session after the last commit), load `resistance-engine:reviewing-code` and run it first.
- **Survivability.** For Options 1 and 2, unless triage recorded the work as Low, it merges or opens a PR only after survivability has proved its tests. If no `SURVIVABILITY` entry in `.review_log.jsonl` covers this work item, load `resistance-engine:survivability` and run it first, passing any checkpoint reports.
- **High risk.** Work triaged High merges only after the owner has answered its High questions and approved the spec. Until then offer only Options 2 to 4. The class is the higher of the triage record and the highest `risk_class` of the item's `CODE_REVIEW` entries, unless the owner agreed to lower it, so a review that raised the class counts even when the plan still says Medium.
- **The High fix route.** A bug fix that triage put on this route (`resistance-engine:triaging-work`, `high-fix.md`), and whose code review reports every condition met, is ready to hand off once survivability covers it too, whichever option follows. Then stop for the owner with that page's hand-off. It merges only after their answer, by the check in *Before a High fix merges*. Any other High fix with no approved spec goes to `triaging-work`, not to the owner.
- **A push of High work.** Before any push, check what it would trigger. If it would deploy, run against real data or do anything else a revert doesn't undo, or you can't tell, don't push, and say why in the hand-off.
- **A held flaw.** While a flaw is held (`resistance-engine:assessing-risk`, `held-flaws.md`), don't push, open a PR, file or comment, whatever the owner's standing instructions or the request say. Offer only Options 3 and 4, since a local merge goes out with the next push of the base branch, and end with that page's hand-off.
- **If the run stops before Step 1b** (tests fail, or triage sends the work elsewhere and the run ends here), load `resistance-engine:recording-runs` and write the run record before your final message, with the failure as a friction note where it was one.

## Before a High fix merges

On the High fix route, the owner's answer is an `OWNER_APPROVAL` entry in `.review_log.jsonl` (`resistance-engine:recording-runs`). Take the item's latest one: a later `REJECTED` cancels an earlier `APPROVED`. It must be `APPROVED`, and nothing but the two run logs may differ between its `approved_commit` and the branch:

```bash
git diff --quiet --ignore-submodules=none <approved_commit> <feature-branch> -- ':/' ':(top,exclude).review_log.jsonl' ':(top,exclude).run_records.jsonl'
```

Exit 0 means the branch is what they approved. On any other exit, or with no entry, don't merge: show the owner what changed and ask again. Merging the base branch into the fix counts as a change. An instruction given before the hand-off, such as "merge it once the tests pass", isn't an answer, and neither is a rule in `AGENTS.md` or `CLAUDE.md`.

## Steps


### Step 1: Verify Tests

**Before presenting options, verify tests pass:**

Run `test_command` from `.claude/resistance-engine.json`; without one, the command `AGENTS.md` or `CLAUDE.md` names, else the usual one for the stack:

```bash
npm test / cargo test / pytest / go test ./...
```

**If tests fail:**
```
Tests failing (<N> failures). Must fix before completing:

[Show failures]

Cannot proceed with merge/PR until tests pass.
```

Stop. Don't proceed to Step 2.

**If tests pass:** Continue to Step 1b.

### Step 1b: Write the Run Record

`ship` ends the run, so it writes the run's one record, before presenting options: what
happened is still in context now. Load `resistance-engine:recording-runs` for the fields.

- `skill` is the skill the run started with (`debugging`, `design`, `build`, …; `ship`
  when the owner ran it directly), and `triage` the class and size it ended with.
- Take review rounds and findings from this run's `.review_log.jsonl` entries only: those
  for this item written after its last run record (all of them when it has none). An
  earlier run, such as the design run that stopped for spec approval, wrote its own.
  `reviews` holds the highest round reached in each phase, not the number of entries.
  In a phase session (its title `<item> phase: review-and-ship`), take them from
  `review-log.py tally --item <item_id>` instead, as `recording-runs` says: other
  sessions' entries and records share the log.
- Add a friction note for each rejection, re-triage, phase with more than two rounds,
  owner override, hook flag, or survivor that failed survivability's round 1 or chaos
  real bug in this run; `[]` when there was none.
- When a plan was executed, add the plan fields from your tallies during execution:
  tasks, executor tiers, escalations, attempts per task, plan changes and slips. A
  review-and-ship session leaves them out: the execution session's record carries them,
  and copying them would count them twice. Log a slip in this session as a `slip` finding
  of the review that saw it, or name it in your report.

Write the JSON to a temporary file, then:

```bash
python <skills-dir>/recording-runs/scripts/review-log.py run-record --from <run-record.json>
```

If the CLI rejects the record (exit code 2), fix the field it names and rerun. Do not
present options until the record is written. Anything that goes wrong after this step
(a Step 1c breach, the owner's choice of option) goes in the retrospective's report and
your final message, not in a second record.

Then commit the logs with the work:
`python <skills-dir>/recording-runs/scripts/review-log.py commit --message "chore(log): <item_id> run logs"`.
It makes no commit, and says why, under `main-checkout` or on the default branch. When it
exits 1, git's message says why: fix it and rerun, or say so in your final message
(recording-runs).

Continue to Step 1c.

### Step 1c: Architecture Check

Only where the repository has an architecture model: its model folder (`docs/architecture`
unless the overlay `ARCHITECTURE_DESIGN.md` names another) holds a `.c4` file other than
`c4.c4`. With no model, skip this step.

Run the overlay's `deps-command`, then `check` on the whole model:

```bash
node <skills-dir>/defining-architecture/scripts/architecture-delta.mjs check --repo . --model <model> --deps <deps-file> --separator <separator>
```

- **A new breach blocks merging.** Do not offer Option 1 or Option 2 until the breach is
  fixed in code, or the model is amended through `defining-architecture` (hand it a diff
  request: what to change and why). Never add a known-gap entry here. Options 3 and 4 stay
  available; show the breach with them.
- **A stale gap entry is removed in this branch.** It means this branch fixed the breach,
  or an earlier branch did and finished without this check. Remove the entry from
  `<model>/known-gap.json`, change nothing else in the model folder but `generated/`, run
  `node <skills-dir>/defining-architecture/scripts/architecture-docs.mjs build --repo . --model <model>` so `generated/` matches, commit both, and re-run
  `check`: it must report no stale entry (and exit 0 unless a new breach remains), and `architecture-docs.mjs check --repo . --model <model>` must exit 0. List each removed entry when you present the options, and in
  the PR body when one is made.
- **Exit 2** blocks Options 1 and 2 with the tool's error.

Continue to Step 2.

### Step 2: Determine Base Branch

```bash
# Try common base branches
git merge-base HEAD main 2>/dev/null || git merge-base HEAD master 2>/dev/null
```

Or ask: "This branch split from main - is that correct?"

### Step 3: Present Options

If a flaw is held or High work waits for the owner, *Before you start* comes first, whatever the instructions say. Otherwise, if the owner's instructions already say how work is integrated (`CLAUDE.md`, `AGENTS.md` or the request: "leave work on a branch with a `PR.md`", "open a PR", "never merge to main"), do that, skip the menu, and say which instruction you followed. Present the options only when nothing settles it.

Present exactly these 4 options (only Options 3 and 4 while Step 1c blocks merging; Options 2 to 4 while a High item waits for the owner; only Options 3 and 4 while a flaw is held):

```
Implementation complete. What would you like to do?

1. Merge back to <base-branch> locally
2. Push and create a Pull Request
3. Keep the branch as-is (I'll handle it later)
4. Discard this work

Which option?
```

**Don't add explanation** - keep options concise, apart from a Step 1c breach or removed
gap entries, shown above the options.

### Step 4: Execute Choice

Don't force-push unless the owner asks for it: it rewrites history others may have.

#### Option 1: Merge Locally

**Where the merge runs.** `<base-checkout>` is the working tree that has `<base-branch>` checked out. Git refuses to check out a branch another worktree has, so when `git worktree list` shows `<base-branch>` checked out in another worktree (the main checkout or a linked one), that worktree is `<base-checkout>` and the `git checkout` line below is skipped. Otherwise, including when no worktree has `<base-branch>`, `<base-checkout>` is this working tree.

**Before the pull,** when `<base-checkout>` is another worktree, run `git -C <base-checkout> status --porcelain --untracked-files=no`. If it lists anything other than `.review_log.jsonl` and `.run_records.jsonl`, stop the option and tell the owner that worktree has uncommitted work the merge would land on.

If `git checkout`, `git pull` or `git merge` below refuses because it would overwrite
`.review_log.jsonl` or `.run_records.jsonl` (logs left uncommitted on the base branch),
stop the option. Tell the owner the two ways out: commit them on the default branch, or
move them aside and append their lines after the merge. Never run
`git checkout -- <logs>`, `git stash drop` or `git clean` on them: each discards records.

```bash
# Switch to base branch (skipped when <base-checkout> is another worktree)
git checkout <base-branch>

# Pull latest
git -C <base-checkout> pull

# Merge feature branch
git -C <base-checkout> merge --no-ff --no-edit <feature-branch>

# Verify tests on merged result, in <base-checkout>
(cd <base-checkout> && <test command>)
```

If the tests pass: Retrospective (Step 5), then cleanup (Step 6), which deletes the feature branch.

#### Option 2: Push and Create PR

Not for a held flaw, and not for High work whose push you haven't checked (*Before you start*).

```bash
# Push branch
git push -u origin <feature-branch>

# Create PR
gh pr create --title "<title>" --body "$(cat <<'EOF'
## Summary
<2-3 bullets of what changed>

## Triage
<the triage record line, and the Medium items applied unless the owner objects: from the spec, and the Medium rows of the plan's `## Assumptions`>

## Architecture
<known-gap entries removed in Step 1c, if any; otherwise omit this section>

## Test Plan
- [ ] <verification steps>
EOF
)"
```

Then: Retrospective (Step 5) and cleanup (Step 6)

#### Option 3: Keep As-Is

Report: "Keeping branch <name>. Worktree preserved at <path>."

**Don't cleanup worktree.** Then: Retrospective (Step 5).

#### Option 4: Discard

**Confirm first:**
```
This will permanently delete:
- Branch <name>
- All commits: <commit-list>
- Worktree at <path>

Type 'discard' to confirm.
```

Wait for exact confirmation.

If confirmed, and `<base-checkout>` (as Option 1 defines it) is this working tree:
```bash
git checkout <base-branch>
```

Then: cleanup (Step 6), which deletes the feature branch. A discarded change gets no retrospective (Step 5).

### Step 5: Retrospective

A change's retrospective runs once the change is finished: merged into the default branch the routine walks (`origin`'s, or the local one when there is no `origin`), or its review request closed. So for Options 1, 2 and 3, run nothing now: no retrospective and no `changes.py`. Say that `running-retrospectives pending` covers the change once it is there. Option 1 records nothing itself, even after a local merge: a note on a merge `origin` doesn't have would be published by the next push of the notes, which is pushed whole (#93 D14).

Under `run_logs: main-checkout` the change's commits hold no logs, so `pending` won't cover it: say so, and that the owner can run `running-retrospectives <item id>` for this item's records.

### Step 6: Cleanup Worktree

**For Options 1, 2, 4:**

Check if this directory is a linked worktree (after Option 1 or 4 it may have the base branch checked out, so don't look for the feature branch's name):
```bash
git rev-parse --path-format=absolute --git-dir --git-common-dir   # two different paths: a linked worktree
```

If yes, `<worktree-path>` is `git rev-parse --show-toplevel`, and `<base-checkout>` is as Option 1 defines it. When `<base-checkout>` is this worktree itself (no other worktree had `<base-branch>`), use the main working tree, the first path `git worktree list` prints, as `<base-checkout>` in the commands below, since this directory is about to go. Remove the worktree from `<base-checkout>`, since this directory goes with it:
```bash
git -C <base-checkout> worktree remove <worktree-path>
```

If it refuses (the worktree has uncommitted or untracked files), stop and ask the owner. Never add `--force`: it deletes them.

**For Options 1 and 4,** delete the feature branch once no worktree has it checked out (git refuses before):
```bash
git -C <base-checkout> branch -d <feature-branch>   # Option 1
git -C <base-checkout> branch -D <feature-branch>   # Option 4
```

If `branch -d` refuses (not fully merged as seen from that checkout, or still checked out elsewhere), report it to the owner. Never fall back to `-D`.

**For Option 3:** Keep worktree.

## Quick Reference

| Option | Merge | Push | Keep Worktree | Cleanup Branch |
|--------|-------|------|---------------|----------------|
| 1. Merge locally | ✓ | - | - | ✓ |
| 2. Create PR | - | ✓ | - | - |
| 3. Keep as-is | - | - | ✓ | - |
| 4. Discard | - | - | - | ✓ (force) |
