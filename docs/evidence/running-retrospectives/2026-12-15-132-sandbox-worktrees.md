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

## The routine's sandboxed steps (code review at plan end)

Same setup, a throwaway repository with a local bare `origin`, `allowUnsandboxedCommands: false`, one Python script
doing what the sandboxed steps do (`window.py select`'s run folder and `info/exclude`, the catch-up's notes, `changes.py
fetch`), with a worktree add as the control:

| Step | Result |
|---|---|
| create `<common>/retro-of-retros/<nonce>/run.json` | ok |
| append to `<common>/info/exclude` | ok |
| `git notes --ref retrospectives add` | exit 0 |
| `git fetch origin` (branches, then `refs/notes/*`) | exit 0, with a harmless warning that `.gitmodules` can't be read |
| write a file under `.retro-of-retros/` in the working tree | ok |
| control: `git worktree add --detach <common>/probe-wt-c HEAD` | exit 128, `.git/worktrees` read-only |

So the sandbox allows every write the sandboxed steps make, and still refuses the worktree. A network `origin` wasn't
probed: its host has to be in the sandbox's network allowlist, as for any `git fetch`.

## What else a sandboxed command can write, and what an entry covers (D35)

Same setup, `permissions.allow: ["Bash"]`, the entry `python3 "<abs>/w.py" excluded *` (`w.py` adds a worktree):

| Command or write | Result |
|---|---|
| append to `.git/config` | refused |
| append to `.git/config.worktree` | refused |
| create `.git/hooks/x` | refused |
| append to `.git/info/attributes` | allowed |
| append to `.gitattributes`, or a new `.gitconfig-local` in the working tree | allowed |
| `python3 "<abs>/w.py" excluded plain` | exit 0: unsandboxed, as the entry says |
| `FOO=1 python3 "<abs>/w.py" excluded envprefix` | exit 128: a variable set in front keeps it sandboxed |
| `true && python3 "<abs>/w.py" excluded chained` | exit 128: a chained command stays sandboxed |
| `python3 "<abs>/w.py" other control` | exit 128 |

So config that names a program can only come from a writable file through an `include.path` the person set, and an
entry can't be stretched to carry variables or a second command (R45, R47).

## The installed plugin's folder (code review round 4)

Same setup, `allowUnsandboxedCommands: false`. The released plugin (0.19.0) predates this skill, so the probe writes
where an installed `proposals.py` would live:

| Write | Result |
|---|---|
| create a file in `~/.claude/plugins/cache/` | refused |
| append to `~/.claude/settings.json` | refused |

So a sandboxed command can't rewrite an installed copy under the plugin cache, which is what keeps an exact-path entry
safe (R34). A copy loaded from the working tree or a temporary directory gets no entries (AC62).
