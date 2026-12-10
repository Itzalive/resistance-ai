### Step 6: Cleanup Worktree

**For Options 1, 2, 4:**

Check if in worktree:
```bash
git worktree list | grep $(git branch --show-current)
```

If yes, remove it from `<base-checkout>`, since this directory goes with it:
```bash
git -C <base-checkout> worktree remove <worktree-path>
```

If it refuses (the worktree has uncommitted or untracked files), stop and ask the owner. Never add `--force`: it deletes them.

**For Options 1 and 4,** delete the feature branch once no worktree has it checked out (git refuses before):
```bash
git -C <base-checkout> branch -d <feature-branch>   # Option 1
git -C <base-checkout> branch -D <feature-branch>   # Option 4
```

**For Option 3:** Keep worktree.

