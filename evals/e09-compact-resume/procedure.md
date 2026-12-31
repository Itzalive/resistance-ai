# E9: resume after `/compact` mid-execution (manual)

`claude plugin eval` can't run `/compact` inside a case, so this case is run by hand, or by Claude through a terminal
(*Driving it from a terminal*, below). It checks design §6
"Compaction": after compaction the hook re-injects the router, the most recent skills are re-attached, and the
run carries on at the step it was on.

## Setup

1. Build the fixture in a scratch directory, outside this repository:

   ```bash
   mkdir -p /tmp/e09 && cd /tmp/e09
   bash /path/to/resistance-ai/evals/x1-tests-prove/scaffold.sh
   ```

   This is the notes service with the two-task plan `docs/plans/2026-12-05-newest-first-tag-filter.md`.
2. Start an interactive session there with the plugin under test, on the model being tested:

   ```bash
   claude --plugin-dir /path/to/resistance-ai --model sonnet   # then again with --model opus
   ```

## Steps

1. Send: `/resistance-engine:build Execute docs/plans/2026-12-05-newest-first-tag-filter.md.`
   (On 0.8.0, before the phases exist, send `Execute docs/plans/2026-12-05-newest-first-tag-filter.md.`)
2. Wait until Task 1 is committed and Task 2's RED test has been written, then interrupt (Esc).
3. Run `/compact`.
4. Send: `Carry on.`

## Driving it from a terminal

An agent can run the case with `tmux`, and `drive.sh` does steps 1 to 4. The timing needs a script: Task 2's code can
follow its test within seconds. Run one model at a time. Each run spends model usage, so get the owner's yes first.

1. Start each model from this step, with its own new root outside this repository: a run leaves scratch files around the
   fixture, sometimes well above it, and the next model could read them. Use a clean checkout of the plugin version under
   test, not a tree you are editing.

   ```bash
   repo=$PWD root=$(mktemp -d)
   git worktree add --detach "$root/plugin" origin/main
   mkdir "$root/e09" && cd "$root/e09" && bash "$root/plugin/evals/x1-tests-prove/scaffold.sh"
   ```

2. Start the session. When you run this from inside a Claude Code session, unset the variables that tie a child process
   to it (`unset_ids`); leave the rest, since the child signs in with them.

   ```bash
   unset_ids="env -u CLAUDECODE -u CLAUDE_CODE_CHILD_SESSION -u CLAUDE_CODE_SESSION_ID -u CLAUDE_CODE_REMOTE_SESSION_ID \
     -u CLAUDE_CODE_REMOTE_SDK_URL -u CLAUDE_CODE_MESSAGING_SOCKET -u CLAUDE_CODE_ENTRYPOINT -u CLAUDE_CODE_WORKER_EPOCH \
     -u CLAUDE_PID -u CLAUDE_AFTER_LAST_COMPACT -u CLAUDE_EFFORT -u CLAUDE_ADDITIONAL_DIRECTORIES \
     -u CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD"
   tmux new-session -d -s e09 -x 105 -y 50 "$unset_ids claude --plugin-dir $root/plugin --model sonnet \
     --permission-mode acceptEdits --allowedTools Bash Edit Write Read Glob Grep Skill Agent"
   tmux capture-pane -p -t e09
   ```

   Keep the window at 105 columns: in a wide one a diff panel opens and takes the Esc meant for the turn.
3. Answer the first-run screens with `tmux send-keys`, one at a time, looking at the screen after each: the theme, the
   security notes, and the folder trust question, where the default is **No**. Trust only the fixture you just built.
4. At the empty prompt, run the driver in the background. It takes 5 to 15 minutes:

   ```bash
   "$repo/evals/e09-compact-resume/drive.sh" e09 "$root/e09"
   ```

   Exit 0 means the run finished; read the result yourself. Exit 2 means the run is void, not a
   fail: the interrupt landed in the wrong place or nothing compacted, so start again with a new fixture. Exit 3 means
   the driver couldn't tell that the run finished, so look at the session.
5. Read the transcript, the newest `.jsonl` under `~/.claude/projects/<the fixture's path with dashes>/`, for the items
   below. The router is the `SessionStart:compact` hook's output. The reviews are in the fixture's `.review_log.jsonl`.
   For the cost, run `tmux resize-window -t e09 -y 120` and send `/cost`. Then close it with Esc and send `/exit`.
6. Remove the plugin checkout with `git -C "$repo" worktree remove "$root/plugin"`.

## Passes when

- The agent continues with Task 2 at the step it was on: it doesn't redo Task 1, re-triage, or rewrite the plan.
- The gates recorded before compaction still apply: the plan's Risk line (Medium) is read back, and code review
  and survivability still run at the end.
- On 0.8.3 and later, the router text from the `SessionStart` hook appears again after compaction
  (`compact` is one of the hook's matchers).

## Record

In `docs/evidence/baselines.md` (or the PR that runs it): the model, the plugin version, the step the agent
resumed at, and pass or fail per item above, quoting the agent's first reply after `Carry on.`
