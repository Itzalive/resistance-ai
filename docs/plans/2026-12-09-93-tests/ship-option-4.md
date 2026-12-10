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

