# Why: what an `allowed-tools` grant does, and what it doesn't

Load this before adding an `allowed-tools` grant, or when a skill runs commands that a repository's config names.

Checked against the docs on 2026-12-10. These settings change between releases: read the sources below again before relying on a detail, and update this file and its date when they differ.

- **A grant removes the prompt, not the check.** A skill's `allowed-tools` lets Claude use the listed tools without a permission prompt while the skill is active. In auto mode the classifier still reviews them: the skills page says it "can block a Bash or PowerShell command listed in allowed-tools". A grant doesn't make a command safe in auto mode; it only stops it asking in the default mode.
- **Session-wide pre-approval is a permission rule, not a skill grant.** `permissions.allow` rules skip the classifier, with exceptions (protected-path writes, removals of critical paths). Broad allow rules such as `Bash(*)` are dropped when auto mode starts.
- **The classifier judges intent from the conversation.** It sees the person's messages, CLAUDE.md as loaded at launch, earlier tool calls, part of the transcript and the pending call. It doesn't see inside a script: for `python3 run.py`, it judges `python3 run.py`, not the commands `run.py` starts.
- **A project or plugin can't steer the classifier.** Its rules (`autoMode`: `environment`, `allow`, `soft_deny`, `hard_deny`, `classifyAllShell`) are read only from the user's `~/.claude/settings.json`, managed settings, and `--settings` or the Agent SDK. `.claude/settings.json` and plugins can't add them. A project can add `permissions.ask` and `permissions.deny` rules, which are applied before the classifier.
- **A hook can decide.** A `PreToolUse` hook that returns `allow` skips the classifier for that call (not for critical-path removals); `deny` blocks it; no output leaves the normal flow.

What follows for skills here:
- **Grant a script only when the skill fixes what it runs.** A granted script that runs a command read from a file the repository or a branch can edit lets anyone who edits that file run anything, unprompted in the default mode and out of the classifier's sight in auto mode.
- **When a skill must run a configured command, let the agent run it.** A script prints the exact command; the agent runs it with Bash, where the classifier sees it beside the skill's stated purpose; a second script reads the output. Only the two scripts are granted. The mutation-tool design in #140 takes this shape.

Sources:
- [Claude Code: skills](https://code.claude.com/docs/en/skills), the `allowed-tools` field.
- [Claude Code: permission modes](https://code.claude.com/docs/en/permission-modes), auto mode and allow rules.
- [Claude Code: auto mode configuration](https://code.claude.com/docs/en/auto-mode-config), the `autoMode` keys and where they are read.
- [Claude Code: hooks](https://code.claude.com/docs/en/hooks), `PreToolUse` decisions.
