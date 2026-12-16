---
name: configure
description: Sets a repo up for resistance-engine, or brings it up to date after an upgrade. Proposes a defaults file, a RISK.md draft, settings and replacements for renamed skills, on a branch for the owner.
disable-model-invocation: true
allowed-tools:
  - Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/check-defaults.py" *)
  - Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/find-old-names.py" *)
---

# Configure

Set a repository up for resistance-engine, or bring it up to date after an upgrade. Run it again at any time to check for drift.

`configure` changes which gates later work gets: a `RISK.md` area makes work High, and the defaults file can move the overlays. So **everything it writes is a proposal on its own branch** for the owner to review. Nothing is committed on `main` or `master`, nothing is merged or pushed, and nothing is written outside the repository (not the user's own `~/.claude` settings).

Claude Code may ask the owner before a write under `.claude/`. If a write is refused, don't make it another way (a shell redirect, another tool): put the file's full proposed contents in your report instead, and commit the rest.

**It never lowers a floor.** It may add `RISK.md` areas and raise reviewer models. Removing or narrowing an area, or lowering a model, is the owner's own edit: list it as a suggestion, don't make it.

Put the steps in your task list and tick each off.

## Steps

1. **Branch.** Note the current branch. Unless it is already a `configure` branch, create one with `git switch -c configure/<date>` from the current HEAD. Do this before writing anything. If the working tree has uncommitted changes, stop and ask the owner. Changes to `.review_log.jsonl` and `.run_records.jsonl` alone don't count: every run appends to them, step 7 included.

2. **Detect.** Read the repository, so the rest is grounded in what's there:
   - languages, and the test, lint and build commands: CI config, package manifests, the Makefile, `AGENTS.md` and `CLAUDE.md`;
   - the issue tracker the instructions name (GitHub, GitLab, Jira, Linear, beads, or none);
   - where specs and plans live (look for existing `docs/specs`, `docs/plans` or similar);
   - existing overlays: `RISK.md`, `SPEC_DESIGN.md`, `PLAN_WRITING.md`, `ARCHITECTURE_DESIGN.md`, wherever they are, and an existing `.claude/resistance-engine.json` and `.claude/settings.json`.

3. **Migrate.** Run:

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/find-old-names.py" .
   ```

   It lists every mention of a skill renamed, merged or dropped from 0.9.0 in `CLAUDE.md`, `AGENTS.md` and the overlays, with its replacement. Read each mention in context and edit it to the replacement in a way that keeps the sentence's meaning: for example, "execute with `subagent-driven-development`" becomes "execute with `executing-plans`". Read the files yourself too: the script finds names, not workflows that the phases now cover (a hand-written lifecycle that `build` or `design` replaces is worth pointing out, not deleting).

4. **Defaults file.** Write `.claude/resistance-engine.json` with **only the values that differ from the defaults** in [schema.json](schema.json). Read the schema for each key's type, default and readers. In short:

   | Key | Default | Set it when |
   |---|---|---|
   | `test_command` | none (read from `AGENTS.md`/`CLAUDE.md`) | the repo has one command for its whole suite |
   | `issue_tracker` | none (read from the instructions) | the instructions name a tracker |
   | `code_host` | none (no review-request commands run) | review requests are on GitHub, GitLab or Azure DevOps, and the owner wants a change's retrospective commented on its request |
   | `tracker_comments` | `false` | the owner wants a change's retrospective commented on its work item in `issue_tracker` when no review request takes it |
   | `epics_dir`, `specs_dir`, `plans_dir` | `docs/epics`, `docs/specs`, `docs/plans` | epics, specs or plans already live elsewhere |
   | `retro_catch_up_max` | 25 | runs of `running-retro-of-retros` should catch up fewer or more per-change retrospectives before stopping (at least 1) |
   | `retro_pending_max` | 5 | `running-retrospectives pending` should list a different batch size when no `--max` is given (at least 1) |
   | `overlays.risk`, `.spec_design`, `.plan_writing`, `.architecture_design` | `RISK.md`, `SPEC_DESIGN.md`, `PLAN_WRITING.md`, `ARCHITECTURE_DESIGN.md` at the root | an overlay lives at another path |
   | `reviewer_models` | `opus` for High and for the Medium work-item spec audit and plan review, `sonnet` for Low and Medium epic, architecture and feature audits (`triaging-work`); never code review, which stays `opus`; the work-item spec audit also runs a `sonnet` auditor beside `opus` as a trial that no key sets (`specifying-work-items`' `references/audit.md`) | the owner asks for a stronger reviewer, or a `RISK.md` area that isn't High should get Opus; lowering Medium to `sonnet` is the owner's own edit |
   | `friction_threshold` | none | the owner asks; no skill reads it yet |
   | `run_logs` | `committed` | the repository can't keep the logs in its history (the cost is in recording-runs) |

   Don't write a key to restate its default, and don't guess: a value the repo doesn't show is left out. If no value differs, don't create the file. Then check it:

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/check-defaults.py" .claude/resistance-engine.json
   ```

   Fix every problem it prints. In your report, say why each value is there, since JSON has no comments.

5. **`RISK.md`.** Draft the risk overlay (at `overlays.risk` if set) from what the code shows. Look for:
   - authentication, sessions and permissions;
   - stored data shapes and migrations;
   - outbound mail, webhooks and other messages to people or systems;
   - secrets and credentials;
   - payments and billing;
   - the public API and other contracts with outside callers.

   Use `assessing-risk`'s table: `| Area | Paths | Lenses | Why |`, with real path globs from this repo and lenses from `security`, `privacy`, `ai-and-model`, `data-integrity`, `external-contracts`, `availability-and-cost`, `supply-chain`, `deployment-and-operations`, `correctness`, `test-integrity`, `agent-actions`. If a `RISK.md` exists, keep every area in it and only add; suggest any narrowing in your report instead. Mark the file as a draft for the owner in its first line: it sets which work is High.

6. **Settings.** Propose additions to the repo's `.claude/settings.json`, merged into what is there:
   - the marketplace and plugin, so a fresh checkout or cloud session installs resistance-engine:

     ```json
     {
       "extraKnownMarketplaces": {"resistance-dev": {"source": {"source": "github", "repo": "Itzalive/resistance-ai"}}},
       "enabledPlugins": {"resistance-engine@resistance-dev": true}
     }
     ```

   - `permissions.allow` entries for the commands runs repeat, such as the test command (`"Bash(python3 -m unittest *)"`), so their prompts don't interrupt executors. The plugin's own scripts are allowed by their skills' `allowed-tools` and need no entry.

   Never add a permission for a command that writes outside the working tree (deploys, pushes, database writes).

7. **Commit, record and report.** Commit the proposal on the branch, one commit of the proposal's files only (not the two logs), with a message listing what it adds. Then load `resistance-engine:recording-runs` and write this run's run record, so the retrospective counts `configure` runs like any other: `skill` `configure`, `item_id` the branch name, and `triage` null when nothing was proposed, else `{"size": "small", "risk_class": "high"}` when the proposal writes `RISK.md` or the defaults file (always High), else the class of the diff it proposes. The `RISK.md` hook flagging those two files is expected here, not friction. Then tell the owner, in this order:
   - the branch name, and that nothing is merged;
   - each migrated mention: file, line, old name → new name;
   - each value in the defaults file and why;
   - each `RISK.md` area added, and any narrowing you suggest but didn't make;
   - the settings added;
   - **what can't be set from the repo**, each with its step: a cloud environment setup script that installs the plugin (the environment's settings, not the repo); and an architecture baseline, which `/resistance-engine:defining-architecture` builds in a run of its own.

   Then stop. The owner reviews and merges the branch.
