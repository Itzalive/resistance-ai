# #132 D34: Claude Code's Bash sandbox and `.git/worktrees`

2026-12-15, Claude Code 2.1.347 on Linux (bubblewrap and socat installed), a throwaway repository with one commit.
Each probe is a `claude -p --model haiku` session with `--settings '{"sandbox":{"enabled":true,"autoAllowBashIfSandboxed":true, ...}}'`,
running one command: a Python script that runs `git worktree add --detach "<git common dir>/probe-wt-<name>" HEAD` and
prints git's exit code.

| `excludedCommands` entry | Command run | Result |
|---|---|---|
| none | `git worktree add "<common>/probe-wt" -b probe HEAD` | refused: the sandbox makes `.git/worktrees` read-only; a retry outside the sandbox was refused too |
| `python3 "<abs>/probe.py" excluded` | `python3 "<abs>/probe.py" excluded` | exit 0, worktree created |
| same | `python3 "<abs>/probe.py" other` | refused (read-only) |
| `python3 "<abs>/probe.py" excluded` | `python3 "<abs>/probe.py" excluded <name>` | exit 128: the exact entry doesn't cover extra arguments |
| `python3 "<abs>/probe.py" excluded *` | `python3 "<abs>/probe.py" excluded <name>` | exit 0 |
| `python3 "<abs>/probe.py" excluded:*` | same | exit 0 |
| `python3 "*/sbx/probe.py" excluded *` | same | exit 0: a wildcard inside the quoted path matches across `/` |
| `python3 *probe.py excluded *` (unquoted) | same | exit 128: the entry must keep the quotes |

So the normal sandbox, not only the eval harness's, blocks K5's worktrees, and an exact `excludedCommands` entry lets
one command through. A path wildcard matches any prefix, including a path a sandboxed command could create in the
repository, so D34's entries name the installed script by its exact absolute path and end in ` *` only after the
subcommand.
