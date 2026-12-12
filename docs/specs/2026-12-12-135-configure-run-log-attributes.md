# `configure` sets up the run logs' merge attributes and ignore entries (#135)

Triage: Work item. Risk: High (`RISK.md` floor: `skills/configure/**`). Lenses: test-integrity, agent-actions, data-integrity. Starts at: specifying-work-items.
Status: assumptions surface presented, 2026-12-12; waiting for the owner's answers to Q1–Q3. Split out of #141 by the owner on 2026-12-12, which reverses D2 of `docs/specs/2026-12-10-27-mutation-tools.md` for #135 only.

## 2. Assumptions surface

**What exists today.** `review-log.py commit` appends `<log> merge=union` to `.gitattributes` the first time it commits
the logs (`union_lines`, `skills/recording-runs/scripts/review-log.py:594`; #82 spec rule 3, D3). It skips the lines
with a warning when `.gitattributes` has an uncommitted edit (`:599`), and it refuses an untracked log that
`.gitignore` ignores (`commit_guard`, `:566`; #82 D6). The PR gate and Stop hooks leave `.gitattributes` out of
"the branch's last commit" (`pr-gate-check.py:124`; #82 D5), so a log commit that adds the lines doesn't look like
work done after the review. `configure` has no step for either today (`skills/configure/SKILL.md`).

**What this item adds.** In `configure`, under `run_logs: committed` (or the key unset): check both logs'
`merge` attribute and whether either is ignored, propose the `.gitattributes` lines on the configure branch, and report
the rest. Under `main-checkout`: add nothing. `commit`'s own union step stays as the fallback for repositories that
never ran `configure`.

### Questions for the owner (High)

- **Q1. Does D5 stay?** The hook's exclusion of `.gitattributes` exists because `commit` can add the union lines in a
  log commit. That fallback stays (the issue keeps it), so a repository that never ran `configure` still gets a
  `.gitattributes`-only log commit after its review. **Recommendation: keep D5 and leave `hooks/` and
  `pr-gate-check.py` untouched.** Dropping it would make that fallback commit raise a false "review missing" warning,
  and it would pull a second High area (`hooks/**`, `recording-runs` scripts the hook runs) into this item. R7 (a
  real `.gitattributes` edit after review passes unwarned) stays accepted as Low.
- **Q2. Amending the #140 spec's D2.** D2 is a decision row in an approved spec (`[SPEC-APPROVED]` 2026-12-12), and
  that spec's line 23 and its F2 row name #135 as part of shard 2. The amendment rule ("Amending an
  approved spec") would need a self-review, an audit and your new `[SPEC-APPROVED]` on that spec. **Recommendation:
  don't amend it.** Record the split as D1 of this spec (superseding #140-spec D2 for #135 only), and as append-only
  comments on #135 and #141. Nothing #140 builds changes, and an amendment would add a review round to a spec waiting
  on #159. If you'd rather keep that spec exact, I'll amend it and run its rounds.
- **Q3. An ignored log under `committed`.** `commit` refuses an untracked, ignored log on every run (#82 R8), so a
  repository in that state can't record anything. The issue says "offer the fix that `commit`'s refusal names", which
  names two fixes: remove the `.gitignore` entry, or set `run_logs: main-checkout`. `configure` can't tell which the
  repository meant. **Recommendation: `configure` writes neither.** It reports the entry (file and line, from
  `git check-ignore -v`) with both fixes, and leaves the choice to you as a suggestion, as it does with narrowing a
  `RISK.md` area. Editing `.gitignore` on the branch is the alternative: reversible, since it's a proposal, but it
  overrides a choice the repository stated (the reason D6 refused `git add -f`).

### Assumption log

| id | Assumption | Class | Evidence | Undo |
|---|---|---|---|---|
| A1 | The check uses the same rules as `commit`: `git check-attr merge -- <log>`; `union` → nothing; `unspecified` → append `<log> merge=union`, with a newline first when the file doesn't end in one; any other value → left as it is and reported | Low | VERIFIED: `merge_value`, `union_lines` (`review-log.py:588-617`); #82 AC5, AC22 | revert |
| A2 | `configure` step 1 already stops on an uncommitted change, so `.gitattributes` can't hold someone else's uncommitted edit when this runs; the #82 skip-and-warn case doesn't arise here | Low | VERIFIED: `configure` SKILL.md step 1 | revert |
| A3 | Under `main-checkout`, `configure` adds nothing and removes nothing: union lines already there stay, since they're harmless and removing them is a narrowing for you to make | Low | VERIFIED: the issue ("add nothing"); `configure`'s "it never lowers a floor" stance | revert |
| A4 | An ignored-log check covers tracked logs too (`git check-ignore --no-index`), unlike `commit`'s guard, which only checks untracked ones: a tracked log is committed today but would fail in a fresh clone of a repository that untracks it. Reported, not fixed (Q3) | Medium | VERIFIED: `commit_guard` skips tracked logs (`review-log.py:567`); `git check-ignore` ignores tracked paths without `--no-index` | report only untracked logs |
| A5 | The checks run in a new script, `skills/configure/scripts/check-run-logs.py`, granted in `configure`'s `allowed-tools` like its two existing scripts, and tested in `tests/scripts/`. It reports, and with `--write` appends the union lines; it never edits `.gitignore` or the defaults file. Prose instructions alone would leave the newline rule and the `check-attr` parsing untested. It doesn't import `review-log.py`, since scripts belong to the skill that documents them (`AGENTS.md`); the ~20 duplicated lines are pinned by tests on both sides | Medium | VERIFIED: `configure` frontmatter; `AGENTS.md` "Scripts belong to the skill that documents them" | fold into prose; or share a module |
| A6 | `configure` step 7 commits `.gitattributes` with the rest of the proposal; its "not the two logs" rule still holds | Low | VERIFIED: `configure` step 7 | revert |
| A7 | The step also runs on a re-run (drift check), so a repository configured before this change gets the lines next time | Low | VERIFIED: `configure` intro ("Run it again at any time to check for drift") | revert |
| A8 | `run_logs` is read from the defaults file as `configure` proposes it in step 4, not as committed before, so a repository opting into `main-checkout` in the same run gets no lines | Medium | VERIFIED: step order in `configure` SKILL.md; schema `run_logs` | read the committed value |
| A9 | #82's future-work row "`configure` mentions the union lines when it finds logs already conflicting" is covered by this item and is closed by it | Low | VERIFIED: `docs/specs/2026-12-09-82-commit-run-logs.md:247` | revert |

**Applied unless you object:** A4, A5, A8.

No High assumption is unverified. Q1–Q3 are the High calls.
