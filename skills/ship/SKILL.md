---
name: ship
description: Ship phase. Use when work on a branch is finished: checks tests, records the run and the architecture check, then merges, opens a PR, keeps or discards the branch.
---

# Ship

The last phase: integrate a finished branch. `build` hands over here after code review and, where the class needs it, survivability. The person can also run `/ship` on a branch they finished themselves.

**Core principle:** Verify tests → Record the run → Present options → Execute choice → Clean up.

**Announce at start:** "I'm using the ship skill to complete this work."

## The Process

### Step 0: Check the Triage and the Review

If the work has no triage record (the issue, the spec header, the plan's **Risk** line or the PR description), load `resistance-engine:triaging-work` first: the class decides whether survivability should have run. If no code review was logged for the branch head, run `resistance-engine:reviewing-code` before Step 1. Code review runs on every change, whatever its class.

### Step 1: Verify Tests

**Before presenting options, verify tests pass:**

```bash
# Run project's test suite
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

If this branch executed a plan, append one run record before presenting options, so
later retrospectives can compare plans. Skip this step only when no plan was executed.

Build it from `.review_log.jsonl` entries for this item and your own tallies during
execution: tasks, executor tiers, escalations, attempts per task, tokens per phase,
findings per layer and kind, plan changes and slips. Field shapes are in
the `resistance-engine:recording-runs` skill. Write the JSON to a temporary file, then:

```bash
python <skills-dir>/recording-runs/scripts/review-log.py run-record --from <run-record.json>
```

If the CLI rejects the record (exit code 2), fix the field it names and rerun. Do not
present options until the record is written.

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

Present exactly these 4 options (only Options 3 and 4 while Step 1c blocks merging):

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

#### Option 1: Merge Locally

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

Then: Cleanup worktree (Step 5)

#### Option 2: Push and Create PR

```bash
# Push branch
git push -u origin <feature-branch>

# Create PR
gh pr create --title "<title>" --body "$(cat <<'EOF'
## Summary
<2-3 bullets of what changed>

## Architecture
<known-gap entries removed in Step 1c, if any; otherwise omit this section>

## Test Plan
- [ ] <verification steps>
EOF
)"
```

Then: Cleanup worktree (Step 5)

#### Option 3: Keep As-Is

Report: "Keeping branch <name>. Worktree preserved at <path>."

**Don't cleanup worktree.**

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

Then: Cleanup worktree (Step 5)

### Step 5: Cleanup Worktree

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

## Common Mistakes

**Skipping test verification**
- **Problem:** Merge broken code, create failing PR
- **Fix:** Always verify tests before offering options

**Open-ended questions**
- **Problem:** "What should I do next?" → ambiguous
- **Fix:** Present exactly 4 structured options

**Automatic worktree cleanup**
- **Problem:** Remove worktree when might need it (Option 2, 3)
- **Fix:** Only cleanup for Options 1 and 4

**No confirmation for discard**
- **Problem:** Accidentally delete work
- **Fix:** Require typed "discard" confirmation

## Red Flags

**Never:**
- Proceed with failing tests
- Merge without verifying tests on result
- Offer merge or a PR while the architecture check reports a new breach
- Add a known-gap entry to get a branch through
- Delete work without confirmation
- Force-push without explicit request

**Always:**
- Verify tests before offering options
- Write the run record before offering options when a plan was executed
- Run the architecture check before offering options, where the repository has a model
- Present exactly 4 options (Options 1 and 2 are withheld while the architecture check blocks them)
- Get typed confirmation for Option 4
- Clean up worktree for Options 1 & 4 only

## Integration

**Called by:**
- **build** - after code review and survivability
- **executing-plans** (plan end) - through `build`
- The person, with `/ship`

**Worktrees:** Step 5 removes a worktree that Claude Code or the person created for the branch.
