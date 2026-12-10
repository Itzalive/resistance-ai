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

