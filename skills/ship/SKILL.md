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
- **High risk.** Work triaged High merges only after the owner has answered its High questions and approved the spec. Until then offer only Options 2 to 4.
- **If the run stops before Step 1b** (tests fail, or triage sends the work elsewhere and the run ends here), load `resistance-engine:recording-runs` and write the run record before your final message, with the failure as a friction note where it was one.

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
- Add a friction note for each rejection, re-triage, phase with more than two rounds,
  owner override, hook flag or surviving mutant in this run; `[]` when there was none.
- When a plan was executed, add the plan fields from your tallies during execution:
  tasks, executor tiers, escalations, attempts per task, plan changes and slips.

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

If the owner's instructions already say how work is integrated (`CLAUDE.md`, `AGENTS.md` or the request: "leave work on a branch with a `PR.md`", "open a PR", "never merge to main"), do that, skip the menu, and say which instruction you followed. Present the options only when nothing settles it.

Present exactly these 4 options (only Options 3 and 4 while Step 1c blocks merging; Options 2 to 4 while a High item waits for the owner):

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

If `git checkout`, `git pull` or `git merge` below refuses because it would overwrite
`.review_log.jsonl` or `.run_records.jsonl` (logs left uncommitted on the base branch),
stop the option. Tell the owner the two ways out: commit them on the default branch, or
move them aside and append their lines after the merge. Never run
`git checkout -- <logs>`, `git stash drop` or `git clean` on them: each discards records.

```bash
# Switch to base branch
git checkout <base-branch>

# Pull latest
git pull

# Merge feature branch
git merge <feature-branch>

# Verify tests on merged result
<test command>

# If tests pass
git branch -d <feature-branch>
```

Then: Retrospective (Step 5) and cleanup (Step 6)

#### Option 2: Push and Create PR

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

If confirmed:
```bash
git checkout <base-branch>
git branch -D <feature-branch>
```

Then: Retrospective (Step 5) and cleanup (Step 6)

### Step 5: Retrospective

Before any cleanup (Step 1b committed the logs with the work), load
`resistance-engine:running-retrospectives` with this item's id as its argument.
It runs in a fork, reads this item's records and returns what went wrong and what it proposes; show that to the owner. It applies nothing.

Skip it when the run record from Step 1b has no friction and no findings beyond self-review:
there is nothing to analyse. Say so in one line.

### Step 6: Cleanup Worktree

**For Options 1, 2, 4:**

Check if in worktree:
```bash
git worktree list | grep $(git branch --show-current)
```

If yes:
```bash
git worktree remove <worktree-path>
```

**For Option 3:** Keep worktree.

## Quick Reference

| Option | Merge | Push | Keep Worktree | Cleanup Branch |
|--------|-------|------|---------------|----------------|
| 1. Merge locally | ✓ | - | - | ✓ |
| 2. Create PR | - | ✓ | ✓ | - |
| 3. Keep as-is | - | - | ✓ | - |
| 4. Discard | - | - | - | ✓ (force) |
