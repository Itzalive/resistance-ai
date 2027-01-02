# Agent Instructions

The single source of instructions for AI agents working in this repository. `CLAUDE.md` imports this file, so edit here, not there.

## Core Principles (see `MANIFESTO.md` for full rationale)

`MANIFESTO.md` is the north star. Any deliberate deviation from it requires explicit owner sign-off.

1. **Solve the problem, not just the ticket:** Tie every slice to a verifiable outcome; if it doesn't make the product or system better, don't build it.
2. **Intent and freedom inside hard gates:** Work from the goal, the *why*, and the boundaries - exercise judgement on the *how*, and let mechanical verification and review gates prove safety.
3. **Make deliberate trade-offs:** Lay clean foundations where change is expensive; take explicit, reversible shortcuts where speed teaches more than planning.
4. **Record the mental model:** Stateless sessions have amnesia - log decisions, boundaries, and accepted risks so later sessions don't drift or gold-plate cut scope back in.
5. **Keep artifacts evaluable:** It must take less time to verify an artifact than to produce it; if a spec or diff outgrows human working memory, split it.
6. **Isolate risk and size security to the attacker:** Shard High-risk parts to own their interface contract; name the real threat and existing controls before adding defence.
7. **Prove behaviour, don't police theatre:** Use fast diff-scoped inner-loop tests, mutation evidence, and fresh-context acceptance-criteria review rather than ritualised process steps.
8. **Guardrails live in code, not prompts:** Move repeatable checks into deterministic scripts and keep mechanics out of the context window.
9. **Optimise for total loop time:** Run fast, diff-scoped tests in the inner loop and save full suites for the outer loop; pair a cheap hot-cache self-check with fresh-context review to avoid cold-start bounces, and after three rounds consider stepping back to the spec or design.
10. **Earn every rule and subtract deliberately:** Only add a gate for a real failure seen in a run; demote or delete any check that is subsumed, silent, noisy, or outgrown.

## Architecture

This repo is a plugin of agent skills for Claude Code, Copilot CLI and pi, not an application. The "code" is mostly Markdown that steers models. A few helper scripts live inside the skills, and the tests pin their behaviour.

- `skills/<name>/SKILL.md`: one skill per directory, with frontmatter (`name`, `description`, `user-invocable`, `allowed-tools`) and support files one level deep. Four **phases** (`explore`, `design`, `build`, `ship`) are the `/` commands. **Stages** (`specifying-*`, `planning-features`, `writing-plans`, `executing-plans`, `survivability`) and **shared parts** (`triaging-work`, `assessing-risk`, `reviewing-code`, `recording-runs`) are `user-invocable: false` and are loaded by name (`resistance-engine:<name>`). `configure` and `running-retro-of-retros` are user-only. `tests/test_skill_map.py` pins this map, so update it when you add, rename or move a skill.
- `hooks/`: `session-start` prints `skills/using-resistance-engine/SKILL.md` (the router) at every start and after compaction. A `PostToolUse` hook runs `skills/assessing-risk/scripts/risk-paths.py` on each edit and flags paths that `RISK.md` names as High. A `PreToolUse` hook runs `skills/recording-runs/scripts/pr-gate-check.py` before a PR opens and warns when `.review_log.jsonl` lacks the code review (or, for Medium and High, the survivability) entry. A `Stop` hook runs the same script at each turn end and, once per item per session, makes Claude continue one turn when an approved Medium or High review has no survivability entry (#109).
- `agents/`: read-only reviewer subagents (`auditor`, `risk-assessor`, `code-reviewer`) that skills dispatch, and the tool-less `retro-grouper` and `retro-judge` that `running-retro-of-retros` dispatches.
- Scripts belong to the skill that documents them and are called as `${CLAUDE_SKILL_DIR}/scripts/<tool>` with an `allowed-tools` grant. The main ones: `defining-architecture/scripts/architecture-{delta,docs,records}.mjs` (Node, LikeC4 models), `recording-runs/scripts/review-log.py` (the only writer of `.review_log.jsonl` and `.run_records.jsonl`; never edit those files by hand; its `commit` subcommand commits both logs with the work, #82, and its `tally` subcommand counts what a phase session's run record holds, #63), `build/scripts/phase-gate.py` (reads each phase's gate, and the owner's yes to phase sessions, from the pushed branch, #63, #206), `writing-skills/scripts/check-skill.py` (the skill linter) and `configure/scripts/`.
- `tests/`: repo-level structure tests at the top level. `tests/scripts/` holds the script tests and the `*_contract.py` tests, which assert that specific rules are still present in specific skills. A skill edit that drops a pinned rule fails here.
- `docs/design/skill-architecture.md` is the design behind the current skill map (§ numbers are cited in tests and commits). `docs/plans/` holds dated implementation plans and `docs/evidence/` holds eval baselines and pressure-test history.

## Build & Test

```bash
npm ci --ignore-scripts                            # Install the pinned likec4 (once, and after lockfile changes)
uv run pytest -q                                   # Run the test suite
uv run pytest -q tests/test_skill_map.py           # One file
uv run pytest -q tests/scripts/test_writing_plans_contract.py -k <name>   # One test
python3 skills/writing-skills/scripts/check-skill.py skills/<name>       # Lint one skill (--strict fails on warnings)
python3 evals/e08-description-budget/check.py      # Description budget (also run by the tests)
```

Without `node_modules/likec4`, every `tests/scripts/test_architecture_*` module fails at collection with a RuntimeError that says to run `npm ci`.

Behaviour evals (`evals/<case>/`) run with `claude plugin eval`. They cost model usage, need `bubblewrap`/`socat` and `TMPDIR` outside `/tmp`, and refuse a tree with a hard-linked `.venv`. The exact invocation and flags are in `evals/README.md`; run one case with `--case e01-*` or a group with `--tag <skill>`.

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

## Conventions

- **`RISK.md` areas are always High:** `hooks/**`, `risk-paths.py`, `skills/assessing-risk/**`, `skills/triaging-work/**`, `skills/configure/**`, plus `RISK.md` and `.claude/resistance-engine.json` themselves.
- **Description budget:** the descriptions of model-invocable skills plus agents must total under 3,000 characters, and each stage description must be at most 200 characters. A stage's description names what loads it.
- **`check-skill.py` limits** (e.g. SKILL.md ≤ 500 lines) are enforced over every skill by `tests/test_check_skill_all.py`. Its allowlist must only shrink: an entry that no longer matches fails the test.
- Skill-writing rules (frontmatter, wording, splitting, test-first) are in `skills/writing-skills/SKILL.md`. Read that file directly before you change a skill.
- Overlays (`SPEC_DESIGN.md`, `PLAN_WRITING.md`, `ARCHITECTURE_DESIGN.md`, `RISK.md`) may tighten the shipped defaults but never weaken them.
- Commits and plans cite the issue and the design step, e.g. `(#47 step 10)`.

## Issues

GitHub Issues are the work queue and the source of truth for planned, active and follow-up work.

```bash
gh issue list --state open                  # Find available work
gh issue view <number>                      # Read an issue before starting
gh issue create --title "..." --body "..."  # File follow-up work
gh issue comment <number> --body "..."      # Post status or blocker updates
```

- **Fix or file, in that order.** For a problem you find while working:
  1. Fix it in the same PR, as its own commit, when the fix is in files the PR already touches and existing tests or eval cases cover it.
  2. Otherwise add it to an open issue that already covers the area.
  3. File a new issue only when neither fits.

  A flaw someone could exploit is the exception: this repository is public, so don't file, comment on or push anything about it until the owner says where it goes (`skills/assessing-risk/held-flaws.md`).
- Before merge, a PR clears what it found against its own skill. It defers only items that need the owner's decision or touch a High path, and names each one in the PR description.
- Don't leave TODOs in code, chat or markdown notes.
- When work is blocked or changes scope, comment on the issue so the next person has accurate context.
- Reference the issue number in branches, pull requests and commits.
- An issue closes when its change merges: put `Closes #N` in the PR body. If work stops unfinished, close it with a comment saying why.

## Session completion

Work isn't finished until it's pushed. Before you end a session:

1. **Fix or file** any follow-up work, as the Issues section says.
2. **Run the tests** (`uv run pytest -q`) if anything other than docs changed.
3. **Update the issues you worked on** with a comment on their status.
4. **Push your branch.** Pushing is your job: don't stop with work only in your local copy. The one exception is a flaw someone could exploit: don't push it until the owner says where it goes, and put the patch in your final message.
   ```bash
   git push -u origin <branch>
   git status    # must show "up to date with origin/<branch>"
   ```
   If the push is rejected because the remote has commits you lack, merge them in rather than rebasing history you've already pushed: `git fetch origin <branch> && git merge --no-edit FETCH_HEAD`, then push again. Never force-push a branch someone else may have.
5. **Clean up** stashes you made. Don't delete remote branches unless you're asked to.
6. **Hand off:** say what was done, what's left and which issues track it.

## Releasing

The version lives in six files that must stay in sync: `package.json`, `package-lock.json`, `pyproject.toml`, `uv.lock`, `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`. Always bump them with the script, never by hand:

```bash
uv run python scripts/bump_version.py minor        # major | minor | patch, bumped from the highest current version
uv run python scripts/bump_version.py 1.0.0        # explicit version
uv run python scripts/bump_version.py --check      # list versions; exits 1 if they disagree
```

Pick the bump from the changes since the last release: `patch` for fixes and docs, `minor` for new or changed skill behaviour, `major` for breaking changes. Run the tests, then commit as `chore: bump version to X.Y.Z` and push.

## Non-interactive shell commands

Use non-interactive flags so a command never hangs on a confirmation prompt: `cp`, `mv` and `rm` may be aliased to `-i` on some systems.

- `cp -f`, `mv -f`, `rm -f`, `rm -rf`, `cp -rf`
- `scp` and `ssh`: `-o BatchMode=yes`
- `apt-get -y`
- `brew`: set `HOMEBREW_NO_AUTO_UPDATE=1`
