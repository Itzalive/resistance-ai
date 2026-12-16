# resistance-ai

Canonical repository for the resistance-engine skills and agents. They began as a
fork of [obra/superpowers](https://github.com/obra/superpowers) and are now maintained
independently.

## Layout

- `skills/` - skill directories with their support files
- `agents/` - the plugin's read-only reviewer agents: `auditor` (independent audit of a
  spec, epic, architecture run, feature map, feature or plan), `risk-assessor` (the risk
  register for a High spec and after a plan) and `code-reviewer` (final code review, on Opus). The calling skill
  sets the audit model from the triaged class: Opus for High and for the Medium work-item
  spec audit and plan review, Sonnet for Low and Medium epic, architecture and feature audits
  (`skills/triaging-work/SKILL.md`, "Reviewer models"). As a trial (#162), the work-item spec
  audit adds a Sonnet auditor beside the Opus one; `audit.md` says what decides whether it stays.
- `hooks/` - Claude Code hooks. `session-start` prints the router
  (`skills/using-resistance-engine/SKILL.md`, without its frontmatter) at every session
  start and after compaction. Other harnesses don't run it; there the router is an
  ordinary skill.

## Packaging and consumption

- `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` are the canonical
  Copilot CLI plugin metadata for this repository
- `package.json` remains the metadata surface for VS Code discovery/publishing workflows
  and now also declares the Pi package manifest for skill discovery
- parent repositories should consume this project via a `resistance-engine/` git
  submodule and update the gitlink when adopting canonical changes

## Installation

### GitHub Copilot CLI

Install from the repository-hosted marketplace:

```bash
copilot plugin marketplace add Itzalive/resistance-ai
copilot plugin install resistance-engine@resistance-dev
```

Install directly from a local checkout:

```bash
git clone https://github.com/Itzalive/resistance-ai.git
cd resistance-ai
copilot plugin install .
```

The marketplace metadata lives in `.claude-plugin/marketplace.json`, and the
plugin manifest lives in `.claude-plugin/plugin.json`.

### Pi

Install from GitHub:

```bash
pi install git:github.com/Itzalive/resistance-ai
```

Install from a local checkout:

```bash
git clone https://github.com/Itzalive/resistance-ai.git
cd resistance-ai
pi install .
```

Pi discovers this repository as a package via `package.json` and loads the shared
`skills/` tree. The Claude/Copilot plugin metadata remains unchanged.

### VS Code

This repository does not currently ship a standalone VS Code extension. Its
`package.json` still provides VS Code discovery and publishing metadata, is
currently marked `private`, and also carries the Pi package manifest.

To use this repository from VS Code today, consume it from a parent repository
or extension workspace:

```bash
git submodule add https://github.com/Itzalive/resistance-ai.git resistance-engine
```

There is no public VS Code Marketplace install flow for this repository yet. If
that changes later, document the Marketplace install path separately instead of
changing the local/submodule flow described above.

## Workflow

Work goes through four phases, each a slash command. Each one triages the work first and
moves it to the right phase if it started in the wrong one.

| Phase | Use it for | What it runs |
|---|---|---|
| `/resistance-engine:explore` | An unclear request, several directions, or an epic | Questions that settle scope, then `specifying-epics` |
| `/resistance-engine:design` | A feature, or a Medium or High work item | `defining-architecture`, `planning-features`, `specifying-features`, `specifying-work-items`, to an approved spec |
| `/resistance-engine:build` | A change ready to make, from a one-line fix to a planned work item | `writing-plans` and `executing-plans` (tiered executors, checkpoint reviews, survivability), or a Trivial change with no plan; code review every time |
| `/resistance-engine:ship` | Integrating finished work | Tests, review check, run record, then merge, PR, keep or discard |

When unsure, use `build`. Bugs start with `/resistance-engine:debugging`; skill changes
with `/resistance-engine:writing-skills`. The stage skills are model-only: they're not in
the `/` menu, and the phases load them.

| Stage | What it decides | Approval tag |
|---|---|---|
| `specifying-epics` | Product scope: users, rules, ACs, metrics, capabilities | `[EPIC-APPROVED]` |
| `defining-architecture` | The target architecture model across the epic, cross-cutting decisions, the known gap | `[ARCH-APPROVED]` |
| `planning-features` | The features and their order: decisions first, risky questions early, then value to cost | `[FEATURES-APPROVED]` |
| `specifying-features` | One feature: questions answered, feature ACs, architecture delta, shard map, eval plan, costing | `[FEATURE-APPROVED]` |
| `specifying-work-items` | One work item's intent (a shard of a feature), specified just in time; the design is the plan's | `[SPEC-APPROVED]` (High) |
| `writing-plans` and `executing-plans` | The design document, its groups, checkpoints and survivability | `check-plan.py`, checkpoints |

Risk sets how much process work gets. `triaging-work` (model-only) runs at step 1 of every phase: it takes
the risk class, then the size, and records which phase and stage the work enters at and which gates
apply (spec, owner approval, spec audit, survivability). `assessing-risk`, a model-only
skill triage and the stages load, classifies each change and assumption as Low (decided and logged), Medium
(applied and listed as "applied unless you object") or High (stops for the owner), and
loads only the risk lenses the change calls for. A repo names its own High areas in an
optional root `RISK.md`; code review reclassifies from the diff and sends work back when
it is above its triaged class.

Review outcomes and run records go to `.review_log.jsonl` and `.run_records.jsonl` through
`recording-runs`, a model-only skill whose CLI validates every entry. Evidence and history
behind the skills (pressure tests, field evidence, creation logs) live in `docs/evidence/`.

The architecture model is LikeC4 (`.c4` files). The delta tool that compares it with the
code, `skills/defining-architecture/scripts/architecture-delta.mjs`, needs Node. Every architecture step
is skipped in a repository that has no model.

## Setting a repo up: `/resistance-engine:configure`

Run `/resistance-engine:configure` in a repository to set it up, and again after an upgrade.
It's in the `/` menu only: Claude doesn't start it by itself. It detects the repo's commands,
tracker, spec and plan paths and overlays, then proposes on a new branch, for the owner to
review and merge:

- replacements for mentions of renamed skills in `CLAUDE.md`, `AGENTS.md` and the overlays;
- `.claude/resistance-engine.json`, holding only values that differ from the defaults;
- a draft `RISK.md` from what the code shows (auth, migrations, outbound mail, secrets, payments, public API);
- `.claude/settings.json` entries that install the plugin and allow the test command.

It never commits on `main`, and never removes a `RISK.md` area or lowers a reviewer model.

The defaults file's keys, their defaults and the skills that read them are in
[`skills/configure/schema.json`](skills/configure/schema.json). Check a file with
`python3 skills/configure/scripts/check-defaults.py .claude/resistance-engine.json`.

| Key | Default |
|---|---|
| `test_command` | the command `AGENTS.md` or `CLAUDE.md` names |
| `issue_tracker` | the tracker the instructions name (`github`, `gitlab`, `jira`, `linear`, `beads`, `none`) |
| `epics_dir`, `specs_dir`, `plans_dir` | `docs/epics`, `docs/specs`, `docs/plans` |
| `overlays.risk`, `overlays.spec_design`, `overlays.plan_writing`, `overlays.architecture_design` | `RISK.md`, `SPEC_DESIGN.md`, `PLAN_WRITING.md`, `ARCHITECTURE_DESIGN.md` at the root |
| `reviewer_models` (`low`, `medium`, `high`) | `opus` for High and for the Medium work-item spec audit and plan review, `sonnet` for Low and Medium epic, architecture and feature audits; code review is always Opus; the work-item spec audit also runs a `sonnet` auditor beside `opus` as a trial that no key sets |
| `friction_threshold` | none; no skill reads it yet |

An edit to `.claude/resistance-engine.json` is flagged High by the `RISK.md` hook, like an
edit to `RISK.md`: moving the risk overlay changes which work is High.

## Upgrading past #162

A work-item spec now holds intent only, and the design document holds the design (#162). A spec
written from here on needs a `**Shards:**` line in its header and the sections `## Slices`,
`## Behaviour rules`, `## Capability grounding` and `## Non-goals`; `check-spec.py` fails one
without them. A spec approved before #162 is still valid for planning: re-run `check-spec.py` only
if you amend it, and then bring it to the new template. The spec audit runs one round, and its
non-blocking findings come to the design as known issues (`K<n>`), which `check-plan.py --spec`
requires the design to name. `## Risk` keeps who could be harmed, what must never happen and the
accepted risks; the scored register, the threat model's controls and gaps, and the tests that pin
`## Must not change` live in the design. `check-spec.py` reports a spec's `## Threat model`,
`## Evidence` or scored register as advice, so older specs still pass. A risk closed by existing code
keeps its evidence in the spec's `## Closed risks`.

## Upgrading past #144

The `inline_max_tasks` key is removed (#170): a plan now runs inline when it is one checkpoint
group with no trust-boundary change. A `.claude/resistance-engine.json` that still sets it fails
`configure`'s check with `inline_max_tasks: unknown key`; delete the line.

## Upgrading to 0.9

0.9.0 hides the stage skills from the `/` menu and merges, renames or drops seven skills;
0.9.4 drops two more.
Every stage that keeps its name still loads as `resistance-engine:<stage>` from your
`AGENTS.md` or `CLAUDE.md`; it triages first if it has no triage record. Replace mentions of
the skills below; `/resistance-engine:configure` lists them and proposes the edits:

| Before | From 0.9.0 (0.9.4 where marked) |
|---|---|
| `/resistance-engine:specifying-work-items`, `:writing-plans` and the other stage commands | `/resistance-engine:design` or `/resistance-engine:build` |
| `subagent-driven-development` | `executing-plans` (it picks inline or subagents) |
| `requesting-code-review`, `receiving-code-review` | `reviewing-code` |
| `finishing-a-development-branch` | `ship` |
| `systematic-debugging` | `debugging` |
| `test-driven-development` | `writing-plans`' testing guide, and the rules in `executing-plans`' implementer prompt; `build` for a Trivial change |
| `using-git-worktrees` | Claude Code's built-in worktrees |
| `verification-before-completion` (0.9.4) | `build`'s verify step, or `executing-plans`' plan end for planned work |
| `dispatching-parallel-agents` (0.9.4) | Nothing: current models fan out on their own; `executing-plans` keeps executors one at a time |
| "invoke `using-resistance-engine`" | Not needed: a session hook prints the router |

The overlays (`SPEC_DESIGN.md`, `PLAN_WRITING.md`, `ARCHITECTURE_DESIGN.md`, `RISK.md`) keep
their names, and can now live elsewhere if `.claude/resistance-engine.json` says where. `.review_log.jsonl` keeps its schema; the CLI still accepts the old skill names.
Hooks, phases and plugin agents are Claude Code features: the pi package still loads the
`skills/` tree but isn't tested from 0.9.0.

## Authoring defaults

- `skills/specifying-work-items/SKILL.md` carries the steps and gates, and loads its `references/` at the step that needs each
- `skills/specifying-work-items/references/SPEC_REVIEW_MANIFEST.md` and `skills/specifying-work-items/references/SPEC_RUBRIC.md`
  ship the default spec review behavior
- `skills/writing-plans/SKILL.md` is self-sufficient by default
- the `specifying-work-items` default also carries the shard step, source-of-truth sync, capability
  grounding, one self-review pass and one audit round (sync in SKILL.md, the rest in `references/`)
- the self-contained `writing-plans` default also carries grounding in the repository,
  rule-based sizing, callers and blast radius, checkpoint groups, runbook rules, and
  the `check-plan.py` checks (#144)
- repo-root `SPEC_DESIGN.md`, `PLAN_WRITING.md`, `SPEC_REVIEW_MANIFEST.md`,
  `SPEC_RUBRIC.md`, and `RISK.md` are optional overlays only
- overlays may tighten or extend the shipped defaults, but may not weaken them
- malformed or contradictory overlays are blocking conditions
