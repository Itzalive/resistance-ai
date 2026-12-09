## Finished changes

For `pending`, run these steps in order from the repository root. `changes.py` is `python3 "${CLAUDE_SKILL_DIR}/scripts/changes.py"`. Read `code_host` and `issue_tracker` from `.claude/resistance-engine.json`; the commands for each value are in [references/hosts.md](references/hosts.md). An id from a host listing, a log or a report reaches a command only after the check named for it.

1. **Fetch the records.** `changes.py fetch`. A non-zero exit stops the routine with its message: selecting without the remote's records would redo their retrospectives. With no `origin` it says so and exits 0. Show the owner any note it says it dropped, with the command it prints to read it.
2. **Select.** Where `code_host` is set, list the review requests closed without merging as `references/hosts.md` says, and pass each as `--extra <base>...<head>`. Then `changes.py pending [--since <rev>] [--extra <base>...<head> ...]`. It prints `{"changes": [{"change", "target", "log_lines"}], "remaining", "start", "walked"}`. When it exits 2 saying no retrospective is recorded yet, stop and ask the owner for a start point, giving the commit and the count it printed; never choose one yourself. Any other exit 2 stops the routine with its message.
3. **Retrospect** each entry: follow `## A change's report` with `change <change>`, and write the report to a new temporary file outside the repository.
4. **Record** it: `changes.py record <change> --report <file>`. It prints `recorded retrospective <change> on <target>`. Exit 1 (the target already has a note) skips the change. Exit 2 means the report needs fixing: fix it and record again.
5. **Push the records.** `changes.py push`. If it fails, post no comment in step 6: list the changes it left local, and say that `comment <change>` posts each one once a later push has gone through.
6. **Comment, where configured.** Only after step 5 pushed, or when there is no `origin`. For each change recorded:
   - Read its note with `changes.py show <change>` and write the output to a new temporary file. The comment's body is that stored note, never step 3's file: the fetch may have kept another clone's report.
   - The target is the change's review request where `code_host` finds one, and its number must match `^[0-9]+$`. Else, where `issue_tracker` is set, it is the work item named in `items` of the summary block in `show`'s output, never the prose or a log, when the id matches that tracker's pattern in `references/hosts.md`. Else there is no comment.
   - Read the target's comments first, and skip it when one already starts with this change's marker line (two clones running at once).
   - Post the body as a file, never on a command line. A failed comment is reported; it doesn't undo the note.
7. **Report** each change recorded, each comment posted, skipped or failed, `start` and `remaining`, and the proposals from the reports. The routine writes no run record and commits nothing.

For `comment <change>`, run step 6 for that change only, then report. `changes.py show` exits 2 when `<change>` isn't a full commit id or a `<base>...<head>` pair of them, and exits 1 with `no retrospective recorded on <target>` when there is no note: report that and post nothing.
