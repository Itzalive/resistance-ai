# Agent Instructions

This project tracks work items in **GitHub Issues**. Use `gh issue` for the canonical work queue.

## Quick Reference

```bash
gh issue list --state open                # Find available work
gh issue view <number>                    # View issue details
gh issue create --title "..." --body "..."  # Create follow-up work
gh issue comment <number> --body "..."    # Post status or blocker updates
gh issue close <number> --comment "..."   # Close completed work
```

## GitHub Issues Workflow

- GitHub Issues are the canonical source of truth for planned, active, and follow-up work.
- Start by identifying the relevant issue number and reading it with `gh issue view <number>`.
- If you discover new work, file or update a GitHub issue instead of leaving ad hoc TODOs in code, chat, or markdown notes.
- When work is blocked or changes scope, leave a comment on the issue so the next person can pick up accurate context.
- Reference the issue number in related branches, pull requests, and commits when it is practical to do so.
- Close the issue once the work is complete, or leave a clear closing comment explaining why it was not finished.

## Working on the plugin with the plugin

Sessions in this repo follow the **released** plugin, never the working tree. A session that is editing a skill must not be guided by its half-edited copy, or a bad edit can weaken the process meant to catch it.

- `.claude/settings.json` enables `resistance-engine@resistance-dev`, installed from this repo's `main` branch on GitHub. Claude Code asks once to trust the marketplace.
- Cloud sessions don't load the plugin from project settings. Install it in the environment's setup script:

  ```bash
  claude plugin marketplace add Itzalive/resistance-ai
  claude plugin install resistance-engine@resistance-dev --scope user
  ```

- To try an edited skill, load the working tree in a separate run: `claude --plugin-dir .`, the skill's eval cases (`claude plugin eval .`), or its contract tests. Don't load it in the session doing the edit.
- Read skill files directly when researching or changing them. Don't load the installed copy of a skill to guide work on that skill.
- A change to a skill is judged by its tests and eval cases, not by the session that wrote it.

## Releasing

The version lives in five files that must stay in sync: `package.json`, `pyproject.toml`, `uv.lock`, `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`. Always bump them with the script, never by hand:

```bash
uv run python scripts/bump_version.py minor        # major | minor | patch, bumped from the highest current version
uv run python scripts/bump_version.py 1.0.0        # explicit version
uv run python scripts/bump_version.py --check      # list versions; exits 1 if they disagree
```

Pick the bump from the changes since the last release: `patch` for fixes and docs, `minor` for new or changed skill behaviour, `major` for breaking changes. Run the tests, then commit as `chore: bump version to X.Y.Z` and push.

## Non-Interactive Shell Commands

**ALWAYS use non-interactive flags** with file operations to avoid hanging on confirmation prompts.

Shell commands like `cp`, `mv`, and `rm` may be aliased to include `-i` (interactive) mode on some systems, causing the agent to hang indefinitely waiting for y/n input.

**Use these forms instead:**
```bash
# Force overwrite without prompting
cp -f source dest           # NOT: cp source dest
mv -f source dest           # NOT: mv source dest
rm -f file                  # NOT: rm file

# For recursive operations
rm -rf directory            # NOT: rm -r directory
cp -rf source dest          # NOT: cp -r source dest
```

**Other commands that may prompt:**
- `scp` - use `-o BatchMode=yes` for non-interactive
- `ssh` - use `-o BatchMode=yes` to fail instead of prompting
- `apt-get` - use `-y` flag
- `brew` - use `HOMEBREW_NO_AUTO_UPDATE=1` env var
