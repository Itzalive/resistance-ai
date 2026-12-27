# resistance-ai

A risk-scaled agentic software engineering workflow for **Claude Code**, **GitHub Copilot CLI**, and **Pi**.

Resistance Engine gives AI agents clear intent and freedom to build, while enforcing safety at the boundaries with deterministic scripts, mutation-checked tests, and independent review gates.

Read the full engineering philosophy in [`MANIFESTO.md`](MANIFESTO.md).

---

## Why it exists

* **Scale process to risk, not ceremony.** A one-line fix shouldn't pay for a spec, and a sensitive trust boundary shouldn't drag an entire feature into High-risk overhead.
* **Record the mental model.** Stateless AI sessions have amnesia; living architecture models, decision logs, and accepted-risk records prevent drift across sessions.
* **Just-in-time analysis.** Specs hold intent only (problem, slices, behaviour rules, acceptance criteria); plans are code-free design documents; execution moves forward-only on the branch.
* **Guardrails in code, not prompts.** Repeatable checks, log validation, and risk-path detection run as deterministic scripts and hooks—reserving context and human attention for judgement.

---

## Quick Start

### 1. Install

#### Claude Code

The primary harness; includes hooks and plugin agents.

```bash
claude plugin marketplace add Itzalive/resistance-ai
claude plugin install resistance-engine@resistance-dev
```

#### GitHub Copilot CLI

```bash
copilot plugin marketplace add Itzalive/resistance-ai
copilot plugin install resistance-engine@resistance-dev
```

#### Pi

```bash
pi install git:github.com/Itzalive/resistance-ai
```

#### VS Code / Git submodule

Consume the shared `skills/` tree in a parent repo.

```bash
git submodule add https://github.com/Itzalive/resistance-ai.git resistance-engine
```

### 2. Configure your repository

Run `/resistance-engine:configure` inside your target repository. It inspects your test command, issue tracker, spec/plan directories, and risk-sensitive paths, then proposes a setup branch containing:

* `.claude/resistance-engine.json` (only values that differ from defaults)
* A draft `RISK.md` naming High-risk areas (auth, migrations, outbound mail, secrets, payments, public APIs)
* `.claude/settings.json` entries enabling the plugin and test command

It never commits directly to `main`, never removes a `RISK.md` area, and never lowers a reviewer model.

---

## How the Workflow Works

Work enters through four slash-command phases. Each phase triages the work first (`triaging-work`) and routes it to the right stage if it started in the wrong one.

| Phase | Use it for | What it runs |
|---|---|---|
| `/resistance-engine:explore` | An unclear request, several directions, or an epic | Discovery questions, then `specifying-epics` |
| `/resistance-engine:design` | A feature, or a Medium or High work item | `defining-architecture`, `planning-features`, `specifying-features`, `specifying-work-items` to an approved spec |
| `/resistance-engine:build` | A change ready to make, from a one-line fix to a planned work item | `writing-plans` and `executing-plans` (inline or per-group executors, mutation checkpoints, survivability), or a Trivial change with no plan; code review every time |
| `/resistance-engine:ship` | Integrating finished work | Full test suites, review gate check, run record, then merge, PR, keep, or discard |

When unsure, start with `/resistance-engine:build`. Bugs start with `/resistance-engine:debugging`; skill edits start with `/resistance-engine:writing-skills`.

### How decisions scale with risk

`assessing-risk` scores each risk by impact and likelihood, with hard High-risk floors for one-way doors (data loss/corruption, migrations, external contracts, auth, secrets, and paths listed in `RISK.md`):

* **Low:** Decide, log with evidence, and carry on.
* **Medium:** Apply a defensible default and list it under *Applied unless you object* at the next checkpoint.
* **High:** Stop for owner sign-off. A bug fix that only restores intended behaviour (the High fix route) is prepared on a branch first, and stops before it merges. High-risk parts are sharded into their own work item that owns the interface contract so the rest of the feature can move fast.

Every change—even a Trivial one-line edit—pays a minimum safety floor: triage, a cheap hot-cache fork self-check, a fresh-context Opus code review, and a run record.

### Stages & verification

| Stage | What it decides | Gate |
|---|---|---|
| `specifying-epics` | Product scope: users, rules, ACs, metrics, capabilities | `[EPIC-APPROVED]` |
| `defining-architecture` | Target LikeC4 architecture model, cross-cutting decisions, known gaps | `[ARCH-APPROVED]` |
| `planning-features` | Features and value-to-cost order (decisions and risky questions first) | `[FEATURES-APPROVED]` |
| `specifying-features` | Feature ACs, architecture delta, shard map, eval plan | `[FEATURE-APPROVED]` |
| `specifying-work-items` | One work item's intent (behaviour rules, ACs, non-goals, risk) | `check-spec.py`, audit, `[SPEC-APPROVED]` (High) |
| `writing-plans` & `executing-plans` | Code-free design doc, checkpoint groups, diff-scoped mutation checks, survivability | `check-plan.py`, checkpoints, code review, survivability |

* **Architecture models:** Optional. Uses LikeC4 (`.c4` files) and a Node-based delta tool (`architecture-delta.mjs`). All architecture steps are skipped in repos without a model.
* **Run telemetry:** Review outcomes and run records are appended to `.review_log.jsonl` and `.run_records.jsonl` via `recording-runs` so retrospectives can calibrate risk thresholds and prune noisy checks. In Claude Code each line also carries the session's token counts by model and subagent type (never cost or transcript text) and a short hash of the session id. The logs are committed by default, so a public repository publishes them; `run_logs: main-checkout` keeps them out of commits.

---

## Configuration & Overlays

All configuration keys and defaults are defined in [`skills/configure/schema.json`](skills/configure/schema.json). Validate a config file with:

```bash
python3 skills/configure/scripts/check-defaults.py .claude/resistance-engine.json
```

Repositories can layer optional root-level overlays (`RISK.md`, `SPEC_DESIGN.md`, `PLAN_WRITING.md`, `ARCHITECTURE_DESIGN.md`) to tighten or extend the shipped defaults for their own domain. Edits to `RISK.md` or `.claude/resistance-engine.json` are automatically flagged High-risk.

---

## Repository Layout

* `MANIFESTO.md` — Engineering philosophy, decision heuristics, and rationale
* `AGENTS.md` — Instructions for working on this repository
* `skills/` — Phase, stage, and shared skills with their deterministic scripts and references
* `agents/` — Read-only reviewer subagents (`auditor`, `risk-assessor`, `code-reviewer`, `retro-grouper`, `retro-judge`)
* `hooks/` — `hooks.json` and the `session-start` router; the hook scripts (`risk-paths.py`, `pr-gate-check.py`) live with their skills
* `docs/evidence/` — Eval baselines and field evidence behind workflow decisions

---

*Originally forked from [obra/superpowers](https://github.com/obra/superpowers) and now maintained independently.*
