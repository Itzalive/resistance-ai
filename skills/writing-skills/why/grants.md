# Why: what an `allowed-tools` grant does, and what it doesn't

Load this before adding an `allowed-tools` grant, or when a skill runs commands that a repository's config names.

Checked against the docs on 2026-12-10. These settings change between releases: read the sources below again before relying on a detail, and update this file and its date when they differ. Lines marked *Inferred* are not stated in the docs.

What the docs say:
- **A grant removes the prompt, not the check.** A skill's `allowed-tools` lets Claude use the listed tools without a permission prompt. In the main conversation the grant clears when the person sends a message after the turn that loaded the skill. In auto mode the classifier still reviews Bash: the skills page says it "can block a Bash or PowerShell command listed in allowed-tools".
- **A project skill's grant applies even in a `-p` run in a folder never trusted,** so a grant applies in any folder Claude Code runs in, trusted or not. `allowManagedPermissionRulesOnly` makes Claude Code ignore grants in project and personal skills.
- **Session-wide pre-approval is a permission rule, not a skill grant.** `permissions.allow` rules skip the classifier, with exceptions (protected-path writes, removals of critical paths). Broad allow rules such as `Bash(*)` are dropped when auto mode starts.
- **What the classifier sees:** the person's messages, CLAUDE.md as loaded at launch, tool calls other than some read-only lookups such as file reads, part of the transcript, the pending call, and `classifierContext` notes that a `PostToolUse` hook adds to a result.
- **What can steer it:**
  - `autoMode` rules (`environment`, `allow`, `soft_deny`, `hard_deny`, `classifyAllShell`), read only from the user's `~/.claude/settings.json`, managed settings, and `--settings` or the Agent SDK, never from `.claude/settings.json`. Plugins aren't among the listed places.
  - an instruction in the project-root CLAUDE.md, which "steer[s] both Claude and the classifier".
  - a `PostToolUse` hook's `classifierContext` (*Inferred:* a plugin's hooks can return it).

  A project can also add `permissions.ask` and `permissions.deny` rules, which are applied before the classifier.
- **A `PreToolUse` hook's `allow`** skips the permission prompt (not for critical-path removals); deny and ask rules still apply. The docs say it skips the classifier's review only for `SendMessage`. `deny` blocks the call; no output leaves the normal flow.

*Inferred:* the docs don't say the classifier reads a script's contents, and file reads are among the lookups it doesn't see. Assume that for `python3 run.py` it judges `python3 run.py`, not the commands `run.py` starts.

What follows for skills in this plugin:
- **Grant a script only when the skill fixes what it runs.** A granted script that runs a command read from a file the repository or a branch can edit lets anyone who edits that file run anything: unprompted in the default mode, and, by the inference above, out of the classifier's sight in auto mode.
- **When a skill must run a configured command, let the agent run it.** A script prints the exact command; the agent runs it with Bash, where the permission mode sees it beside the skill's stated purpose; a second script reads the output. Only the two scripts are granted.

Sources:
- [Claude Code: skills](https://code.claude.com/docs/en/skills), the `allowed-tools` field.
- [Claude Code: permission modes](https://code.claude.com/docs/en/permission-modes), auto mode, allow rules and `classifierContext`.
- [Claude Code: auto mode configuration](https://code.claude.com/docs/en/auto-mode-config), the `autoMode` keys, where they are read, and CLAUDE.md.
- [Claude Code: hooks](https://code.claude.com/docs/en/hooks), `PreToolUse` decisions.
- [Claude Code: permissions](https://code.claude.com/docs/en/permissions), how hook decisions and rules combine.
