# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Issue Tracker

This project tracks work in **GitHub Issues** (see `AGENTS.md` for the full workflow).

### Quick Reference

```bash
gh issue list --state open                # Find available work
gh issue view <number>                    # View issue details
gh issue create --title "..." --body "..."  # Create follow-up work
gh issue comment <number> --body "..."    # Post status or blocker updates
gh issue close <number> --comment "..."   # Close completed work
```

### Rules

- Use GitHub Issues for ALL follow-up work — do NOT leave TODOs in code, chat, or markdown notes
- Reference the issue number in related branches, pull requests, and commits

## Session Completion

**When ending a work session**, you MUST complete ALL steps below. Work is NOT complete until `git push` succeeds.

**MANDATORY WORKFLOW:**

1. **File issues for remaining work** - Create GitHub issues for anything that needs follow-up
2. **Run quality gates** (if code changed) - Tests, linters, builds
3. **Update issue status** - Close finished work, update in-progress items
4. **PUSH TO REMOTE** - This is MANDATORY:
   ```bash
   git pull --rebase
   git push
   git status  # MUST show "up to date with origin"
   ```
5. **Clean up** - Clear stashes, prune remote branches
6. **Verify** - All changes committed AND pushed
7. **Hand off** - Provide context for next session

**CRITICAL RULES:**
- Work is NOT complete until `git push` succeeds
- NEVER stop before pushing - that leaves work stranded locally
- NEVER say "ready to push when you are" - YOU must push
- If push fails, resolve and retry until it succeeds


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

## Releasing

Bump versions with `scripts/bump_version.py` (see `AGENTS.md`). Never edit version strings by hand.

```bash
uv run python scripts/bump_version.py minor        # or major / patch / X.Y.Z
uv run python scripts/bump_version.py --check      # fails if manifests disagree
```

## Architecture Overview

This repo is a plugin of agent skills (Claude Code, Copilot CLI, pi), not an application. The "code" is mostly Markdown that steers models. A few helper scripts live inside the skills, and the tests pin their behaviour.

- `skills/<name>/SKILL.md`: one skill per directory, with frontmatter (`name`, `description`, `user-invocable`, `allowed-tools`) and support files one level deep. Four **phases** (`explore`, `design`, `build`, `ship`) are the `/` commands. **Stages** (`specifying-*`, `planning-features`, `writing-plans`, `executing-plans`, `survivability`) and **shared parts** (`triaging-work`, `assessing-risk`, `reviewing-code`, `recording-runs`) are `user-invocable: false` and are loaded by name (`resistance-engine:<name>`). `configure` is user-only. `tests/test_skill_map.py` pins this map, so update it when you add, rename or move a skill.
- `hooks/`: `session-start` prints `skills/using-resistance-engine/SKILL.md` (the router) at every start and after compaction. A `PostToolUse` hook runs `skills/assessing-risk/scripts/risk-paths.py` on each edit and flags paths that `RISK.md` names as High.
- `agents/`: read-only reviewer subagents (`auditor`, `risk-assessor`, `code-reviewer`) that skills dispatch.
- Scripts belong to the skill that documents them and are called as `${CLAUDE_SKILL_DIR}/scripts/<tool>` with an `allowed-tools` grant. The main ones: `defining-architecture/scripts/architecture-{delta,docs,records}.mjs` (Node, LikeC4 models), `recording-runs/scripts/review-log.py` (the only writer of `.review_log.jsonl` and `.run_records.jsonl`; never edit those files by hand), `writing-skills/scripts/check-skill.py` (the skill linter) and `configure/scripts/`.
- `tests/`: repo-level structure tests at the top level. `tests/scripts/` holds the script tests and the `*_contract.py` tests, which assert that specific rules are still present in specific skills. A skill edit that drops a pinned rule fails here.
- `docs/design/skill-architecture.md` is the design behind the current skill map (§ numbers are cited in tests and commits). `docs/plans/` holds dated implementation plans and `docs/evidence/` holds eval baselines and pressure-test history.

## Conventions & Patterns

- **Don't let the plugin being edited guide the edit.** Sessions follow the released plugin from `main`, not the working tree. Read skill files directly; test changes with `claude --plugin-dir .`, evals or contract tests in a separate run (`AGENTS.md`, "Working on the plugin with the plugin").
- **`RISK.md` areas are always High:** `hooks/**`, `risk-paths.py`, `skills/assessing-risk/**`, `skills/triaging-work/**`, `skills/configure/**`, plus `RISK.md` and `.claude/resistance-engine.json` themselves.
- **Description budget:** the descriptions of model-invocable skills plus agents must total under 3,000 characters, and each stage description must be at most 200 characters. A stage's description names what loads it.
- **`check-skill.py` limits** (e.g. SKILL.md ≤ 500 lines) are enforced over every skill by `tests/test_check_skill_all.py`. Its allowlist must only shrink: an entry that no longer matches fails the test.
- Skill-writing rules (frontmatter, wording, splitting, test-first) are in `skills/writing-skills/SKILL.md`. Read that file directly before you change a skill.
- Overlays (`SPEC_DESIGN.md`, `PLAN_WRITING.md`, `ARCHITECTURE_DESIGN.md`, `RISK.md`) may tighten the shipped defaults but never weaken them.
- Commits and plans cite the issue and the design step, e.g. `(#47 step 10)`.
- Use non-interactive flags (`cp -f`, `rm -f`, `apt-get -y`) so commands never stop at a prompt.
