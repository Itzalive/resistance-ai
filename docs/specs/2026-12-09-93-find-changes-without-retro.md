# Find finished changes without a retrospective, without assuming GitHub (#93)

Triage: Work item. Risk: High (one-way door: comments posted to a code host or tracker, a notes ref pushed to `origin`; `RISK.md`: `skills/configure/**` for a new `code_host` key). Lenses: agent-actions, external-contracts, ai-and-model, correctness.
Status: draft, assumptions surface for the owner. Depends on #82 and #80.

## Assumptions surface

The owner's decisions taken as given: the record is a git note on the change's commit under
`refs/notes/retrospectives`, plus a comment through an adapter where a code host or tracker is configured (option
(c), 2026-12-09); the routine fetches the notes ref before selecting and pushes it after recording when `origin`
exists (2026-12-09).

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | No host is assumed today: `issue_tracker` (`github`, `gitlab`, `jira`, `linear`, `beads`, `none`) is the only host-like setting, and no key names a code host | VERIFIED | Low | `configure/schema.json` | revert |
| A2 | With #82, a merge's first-parent diff holds its branch's log lines, and #80's `gather.py --change` reads them | VERIFIED | Low | #82, #80 specs | revert |
| A3 | `ship` Step 5 runs `running-retrospectives` with the item id before cleanup today | VERIFIED | Low | `ship/SKILL.md` Step 5 | revert |

**Applied unless you object:**

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A4 | A **change** is a first-parent commit of the default branch after the start point that changes something other than the two logs (a merge, a squash, or a direct commit). Log-only commits (a marker branch's merge excepted, since it changes nothing else) are not changes | UNVERIFIED | Medium | none | narrow to merge commits only |
| A5 | The **start point** defaults to the first first-parent commit of the default branch whose diff added log lines (before it there are no runs to read); `--since <rev>` overrides it | UNVERIFIED | Medium | #93 "since a start point that added log lines" | change the default |
| A6 | Selection is a script, `running-retrospectives/scripts/changes.py pending`, git only: it lists changes with no note under `refs/notes/retrospectives`, oldest first, at most `--max` (default 5), with each one's `log_lines` from #80's reading. Review requests closed without merging come from the skill through the host adapter and are passed in as `<base>...<head>` | UNVERIFIED | Medium | #93 "selection is a script" | revert |
| A7 | Recording is a script step, `changes.py record <rev> --report <file>`: it runs #80's `summary.py` check, refuses a report whose marker names another change, and writes the note with `git notes --ref retrospectives add`. It never overwrites a note. A change with no log lines gets a one-line report and a summary block with zero counts, recorded the same way, so it isn't rechecked and #132 can count skipped `ship`s | UNVERIFIED | Medium | none | revert |
| A8 | The closed review request's record is a note on its head commit | UNVERIFIED | Medium | none | a note on its base instead |
| A9 | A new `code_host` key (`github`, `gitlab`, `azure-devops`, `none`) says where review requests are; without it, no review-request adapter runs and only `issue_tracker`'s comment (if any) is posted. The adapters are prose in a reference file (the commands per host), not scripts | UNVERIFIED | Medium | none | revert |
| A10 | The comment posted is the whole report (its marker and summary block are hidden comments), on the change's review request where `code_host` finds one, else on the work item in `issue_tracker`. Posting is part of the record, not a question to the owner each time: the owner chose (c) | UNVERIFIED | Medium | owner, 2026-12-09 | stop posting; notes only |
| A11 | `ship` Step 5 stops running the retrospective inline and says the routine covers the change once it merges or closes. For Option 1 (a local merge, no review request) the change is finished at the merge, so `ship` runs #80 on the merge commit and records it with `changes.py record` | UNVERIFIED | Medium | #93 "`ship` changes" | revert |
| A12 | The routine is `running-retrospectives` with the argument `pending`, so a person or a schedule starts it the same way | UNVERIFIED | Medium | none | rename |
| A13 | Report text posted to a host is model output that may quote log text; #80's D5 keeps log text in code spans and out of the summary block | UNVERIFIED | Medium | #80 D5 | revert |

## Blocking questions

None beyond the owner's decisions above. The outward actions (posting a comment, pushing the notes ref) are the
owner's decision (c) and fetch-and-push; this spec states each command and its target before it runs.
