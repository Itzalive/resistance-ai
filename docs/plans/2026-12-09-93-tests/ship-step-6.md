### Step 6: Cleanup Worktree

**For Options 1, 2, 4:**

Check if this directory is a linked worktree (after Option 1 or 4 it may have the base branch checked out, so don't look for the feature branch's name):
```bash
git rev-parse --git-dir --git-common-dir   # two different paths: a linked worktree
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

If `branch -d` refuses (not fully merged, seen from that checkout), report it to the owner. Never fall back to `-D`.

**For Option 3:** Keep worktree.

