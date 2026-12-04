# Skill architecture: phases, progressive disclosure, gates and the rewrite order

Status: draft for review (issue #47). Design only: no skill changes in this PR.
Covers #47, #48, #49, #50, #52, #53, #56, #57, and the old sharding issues #2, #3, #4 and #7.

## Contents

1. [Decisions already taken](#1-decisions-already-taken)
2. [The problem in numbers](#2-the-problem-in-numbers)
3. [How Claude Code loads skills, and what that allows](#3-how-claude-code-loads-skills-and-what-that-allows)
4. [The design in one page](#4-the-design-in-one-page)
5. [Skill map](#5-skill-map)
6. [Routing: the session hook, the router, phases and triage](#6-routing-the-session-hook-the-router-phases-and-triage)
7. [Size budget and how the heavy skills split](#7-size-budget-and-how-the-heavy-skills-split)
8. [Gate table](#8-gate-table)
9. [Wording rules for the rewrite](#9-wording-rules-for-the-rewrite)
10. [Behaviour register: where behaviour suffered before](#10-behaviour-register-where-behaviour-suffered-before)
11. [Compatibility and versions](#11-compatibility-and-versions)
12. [Testing](#12-testing)
13. [PR order](#13-pr-order)
14. [Operations after ship: a suite, not a phase](#14-operations-after-ship-a-suite-not-a-phase)
15. [Old issues](#15-old-issues)
16. [Alternatives considered](#16-alternatives-considered)
17. [Open questions for review](#17-open-questions-for-review)

## 1. Decisions already taken

From the owner, 2026-12-04:

- **Progressive disclosure goes as far as the skill list.** When the work isn't a build, the build stages' descriptions shouldn't be in context.
- **A `SessionStart` hook is added.** The `using-resistance-engine` text becomes high level: it points to the phases and nothing else.
- **Rewrite rather than patch.** `writing-skills` (#54) has changed a lot and most skills need rewriting anyway, so chaff is cut rather than carried over. Any place where behaviour was seen to suffer is kept as a test (section 10).
- **Claude Code is the only target for now.** Hooks are acceptable as the trigger for a gate. pi, Copilot and Gemini keep working where they can, but aren't tested.
- **Versions:** 0.9.0 for the first breaking change, with several releases expected before the rewrite is finished.
- **Evals** run with the built-in sessions and subagents (`claude plugin eval`, subagent RED/GREEN runs). No cost cap, but usage is limited, so each PR runs only the cases it touches (section 12).
- **#2, #3, #4 and #7 close as superseded** once their behaviour evidence is captured here (section 15).
- **Operations work after `ship`** (investigations, monitoring, the retrospective) is probably a suite of skills, not a phase (section 14).

## 2. The problem in numbers

Measured on `main` at 0.8.0 (`python3 skills/writing-skills/scripts/check-skill.py skills/*/`, `wc -c`):

- **21 skills, all in Claude's skill list on every turn.** 19 of them are also in the `/` menu. About 4,850 characters of descriptions load whether the work is a typo or an epic. The longest descriptions belong to stages that run least often: `assessing-risk` 645, `specifying-features` 422, `planning-features` 415, `defining-architecture` 394.
- **Stage skills route themselves.** `specifying-work-items`' description says "You MUST use this before any creative work". The router adds "even a 1% chance ... you ABSOLUTELY MUST". Together they pull most requests into the spec stage, whatever the risk.
- **Nothing loads the router.** There is no `hooks/` folder, so `using-resistance-engine` runs only if Claude picks it from its description. In the #51 runs, agents found `triaging-work` only from its description; nothing sent them there.
- **Three skills are over what compaction keeps** (about 5,000 tokens): `writing-plans` 41,212 bytes (~10,300 tokens, 791 lines), `specifying-work-items` 31,797 (~7,900, 523 lines), `specifying-epics` 23,631 (~5,900).
- **Chaff:** 51 files inside skills that SKILL.md doesn't link to. 11 of them are evidence or history (`pressure-test-evidence.md`, `investigation-report.md`, `latency-compaction-report.md`, `field-evidence.md`, `CREATION-LOG.md`, `test-pressure-*.md`); most of the rest are manifests and rubrics reached only through another file. Red-flag or rationalisation sections in 15 of the 21 SKILL.md files. 35 references reach `skills/shared/` through `../`.
- **Hidden process gates.** `specifying-epics` still says "Halt after each section" for every epic, the same kind of gate Opus stopped at in `specifying-work-items` on a Medium spec before #51 made it High-only.

## 3. How Claude Code loads skills, and what that allows

From the Claude Code docs ([skills](https://code.claude.com/docs/en/skills), [subagents](https://code.claude.com/docs/en/sub-agents), [hooks](https://code.claude.com/docs/en/hooks), [plugins reference](https://code.claude.com/docs/en/plugins-reference)), checked 2026-12-04, and `skills/writing-skills/why/loading.md`:

| Mechanism | What it does | Hides the description? | Can another skill still load it? |
|---|---|---|---|
| `user-invocable: false` | Out of the `/` menu | **No**: "Description in context, full skill loads when invoked" | Yes |
| `disable-model-invocation: true` | User-only | Yes: "Description not in context" | **No**: Claude Code blocks the Skill call unless the user typed `/name` |
| `paths` | Globs for the files that activate the skill | The docs don't say it hides anything | Yes |
| `skillOverrides`, `/plugin` | Turn skills on or off per settings | Yes | Static per project; doesn't follow the phase |
| A subagent's `skills` field | Puts full skill content into a subagent | Only skills Claude could invoke can be preloaded | n/a |
| A file inside a skill (reference) | Read when the SKILL.md tells Claude to | **Never listed** | Yes, by being read |

Other facts the design depends on:

- **The skill list's budget** is 1% of the context window. Each description plus `when_to_use` is cut at 1,536 characters. When the list overflows, the least-invoked skills lose their descriptions first.
- **After compaction**, Claude Code re-attaches the most recent invocation of each skill, "keeping the first 5,000 tokens of each", within a combined 25,000 tokens filled from the most recent, so "older skills can be dropped entirely". The docs don't mention files read with the Read tool, so they shouldn't be expected to come back.
- **Hooks:** a plugin ships them in `hooks/hooks.json`. `SessionStart` fires on `startup`, `resume`, `clear` and `compact`. Its stdout (or `additionalContext`) is added to Claude's context, capped at 10,000 characters.
- **Subagents** can't start subagents, and don't get the main session's `SessionStart` context.

**Consequence: the only way to keep a stage out of the skill list, and still let a phase use it, is to make the stage a file of the phase skill rather than a skill of its own.** A file loses three things a skill has, and the design replaces each:

| A file loses | Replaced by |
|---|---|
| Re-attachment after compaction | The phase SKILL.md is re-attached instead, and it holds the step list and every load condition. The `compact` hook tells Claude to reload the phase and re-read the current step's file (section 6). |
| Its own frontmatter (`allowed-tools`, `model`, `context: fork`) | It goes on the phase skill. No stage needs `model` or `context: fork` today. |
| Being loaded by more than one skill | Content two phases need stays a model-only skill with a short description (section 5). |

## 4. The design in one page

```
SessionStart hook (startup, resume, clear, compact)
  └─ injects the router: what the phases are, when each applies; after compaction, reload your phase
       │
       ├─ /explore  ─┐
       ├─ /design   ─┤  each phase loads triaging-work first, then reads its own stage files
       ├─ /build    ─┤  at the step that needs them; it hands over to another phase when triage says so
       └─ /ship     ─┘
              │
              └─ shared model-only skills, loaded at a step:
                 triaging-work, assessing-risk, test-driven-development, reviewing-code, logging-reviews

Run directly (in the / menu): systematic-debugging, defining-architecture, writing-skills
Operations suite (after ship, no phase): running-retrospectives (#6), later investigating and monitoring skills (section 14)
```

- **The skill list drops from 21 entries (~4,850 characters of descriptions) to 12** (13 once `running-retrospectives` lands; target under 2,500 characters). The spec, plan, feature and epic stages are no longer listed at all.
- **Routing is done by the hook and the four phase descriptions**, not by stage descriptions competing for the request.
- **Gates that need no judgment move into scripts the stage files run.** A hook runs those scripts where a tool event is the right trigger.

## 5. Skill map

### Skills after the rewrite

| Skill | Role | `/` menu | In skill list | Loaded by, and at which step | After compaction |
|---|---|---|---|---|---|
| `using-resistance-engine` | Router text | Yes (to read it) | **No** (`disable-model-invocation: true`) | The `SessionStart` hook prints its body on every start and compaction | Re-injected by the `compact` hook |
| `explore` | Phase | Yes | Yes | The person, the router, or another phase when triage says "Epic or unclear" | Re-attached (it is the most recent phase skill); its step list says which file to re-read |
| `design` | Phase | Yes | Yes | The person, the router, or triage "Feature" or "Work item" (Medium or High) | Same |
| `build` | Phase | Yes | Yes | The person, the router, or triage "Small", "Trivial", or a Low work item | Same |
| `ship` | Phase | Yes | Yes | `build`'s last step, or the person | Same |
| `triaging-work` | Shared, model-only | No | Yes | Step 1 of every phase, when the work has no triage record; again whenever a stage finds the class higher | The triage record in the issue, spec header, plan Risk line or PR is what persists, not the skill |
| `assessing-risk` | Shared, model-only | No | Yes | `triaging-work` step 1; the plan stage's assessor; `reviewing-code`; `build` before a command that writes outside the working tree | Reloaded at the step that needs it |
| `test-driven-development` | Shared, model-only | No | Yes | `build`'s execute step (by the executor, inline or as a subagent); `systematic-debugging`'s fix step | Reloaded by the executor per task |
| `reviewing-code` | Shared, model-only (merges `requesting-code-review` and `receiving-code-review`) | No | Yes | `build`'s review step; whenever review feedback arrives | Reloaded at the step |
| `logging-reviews` | Shared, model-only (new, from `skills/shared`) | No | Yes | Any stage that writes a review-log entry | Small; reloaded at the step |
| `defining-architecture` | Run directly, and loaded by `design` | Yes | Yes | The person, to baseline a repo; `design`'s architecture step; `build`'s plan stage when a change needs a model diff | Reloaded at the step |
| `systematic-debugging` | Run directly | Yes | Yes | The person; triage sends a bug here first | Re-attached |
| `writing-skills` | Run directly | Yes | Yes | The person, or a session editing a skill | Re-attached |
| `running-retrospectives` | Operations suite (#6) | Yes | Yes | A scheduled task or the person | n/a (one-shot, headless) |

### Where each current skill goes

| Current skill | Becomes | Notes |
|---|---|---|
| `using-resistance-engine` | Router text, injected by the hook | The 1% rule, red flags, the platform sections and `SUBAGENT-STOP` go. Subagents don't get `SessionStart` context anyway. |
| `specifying-epics` | `explore/epic*.md` | |
| brainstorming (#48, new) | `explore/brainstorm*.md` | Runs before the epic stage when there is more than one direction to choose from. |
| `planning-features` | `design/features*.md` | |
| `specifying-features` | `design/feature*.md` | |
| `specifying-work-items` | `design/spec*.md` | |
| `writing-plans` | `build/plan*.md` | |
| `executing-plans`, `subagent-driven-development` | `build/execute-inline.md`, `build/execute-subagents.md` and the two prompt files | SDD's "Inline fast path" and `executing-plans` describe the same path; they merge. |
| `survivability` | `build/survive.md` | |
| `verification-before-completion` | A line in `build`'s finish step and in the router | Dropped as a skill unless its eval case (V1) fails without it. |
| `dispatching-parallel-agents` | The fan-out rule in `build/execute-subagents.md` | Dropped as a skill unless its eval case fails without it. Claude Code's own subagent guidance covers the rest. |
| `using-git-worktrees` | `build`'s isolation step, using Claude Code's built-in worktrees | Dropped as a skill unless its eval case fails without it. |
| `finishing-a-development-branch` | `ship/finish*.md`, plus the run record (#15) | |
| `requesting-code-review`, `receiving-code-review` | `reviewing-code` | One shared skill with two references: asking for review, and acting on feedback. |
| `skills/shared/review-log-jsonl.md`, `scripts/review-log.py` | `logging-reviews` | As proposed on #50. |
| `skills/shared/scripts/architecture-*.mjs`, `architecture/c4.c4` | `defining-architecture/scripts/` | As proposed on #50. |
| `triaging-work`, `assessing-risk`, `test-driven-development`, `systematic-debugging`, `writing-skills`, `defining-architecture` | Stay skills | Rewritten in place where section 7 says so. |

### Names

Phase names are verbs, as slash commands should be (`/build`). New skills are verb-first (`reviewing-code`, `logging-reviews`, `running-retrospectives`). `test-driven-development` and `systematic-debugging` keep their names: they are recognised terms, and renaming them breaks downstream references without changing behaviour (Q5).

## 6. Routing: the session hook, the router, phases and triage

### The hook

`hooks/hooks.json` registers one `SessionStart` hook for `startup|resume|clear|compact`. It runs `hooks/session-start`, a POSIX shell script with no other dependencies, which prints the body of `skills/using-resistance-engine/SKILL.md` without its frontmatter. Target: under 3,000 characters, well inside the 10,000 cap.

### The router text (what `using-resistance-engine` says)

High level only, in about this order:

1. The person's instructions (CLAUDE.md, AGENTS.md, the request) come first.
2. Work goes through a phase, and the phase triages it:
   - `explore`: the scope or the users aren't settled, or there are several directions.
   - `design`: a feature or a work item with behaviour decisions.
   - `build`: a change ready to make, from a one-line fix to a planned work item.
   - `ship`: integrating finished work.

   If unsure, start with `build`. Its first step triages and moves to the right phase.
3. Bugs go to `systematic-debugging` first. Skill edits go to `writing-skills`.
4. After compaction, load the phase skill you were in again and re-read the file for your current step. The triage record (spec header, plan Risk line or PR) says which gates apply.

It names no stage and repeats no gate: those are the phases' job.

### Phase skills

Each phase SKILL.md is a numbered step list, under about 4,000 tokens, so all of it survives compaction. Each step says:

- what to do;
- the stage file to read, and the condition for each optional file;
- which shared skill to load, if any;
- the gate that applies, by the recorded risk class.

Step 1 of every phase is the same: if the work has no triage record, load `triaging-work`. If triage says the work starts in another phase, load that phase and stop.

That gives #47's acceptance:

- `/build` on a one-line fix gives Trivial/Low: tests first where code changes, review, finish. No spec and no plan.
- `/build` on an unclear request: triage says "Epic or unclear", so it loads `explore`.
- A small change under a `RISK.md` path: triage gives High, so it loads `design`, and the #56 hook flags the path even when triage missed it.

**Example: `build` steps** (illustrative, not final text):

1. Triage (as above).
2. Isolate: work on a branch or a built-in worktree, unless the person said otherwise.
3. Plan. Skipped for Trivial. Read `plan.md`, plus:
   - `plan-callers.md` when the change alters an existing signature, shape or output;
   - `plan-dependencies.md` when the repo has an architecture model;
   - `plan-trust-boundary.md` when a risk lens found untrusted input reaching an interpreter;
   - `plan-manual-steps.md` when there are manual steps;
   - `plan-review.md` for self-review, the alignment check, and the fresh-context risk assessor (Medium and High).
4. Execute. Read `execute-inline.md` when the plan is at or under the inline threshold, otherwise `execute-subagents.md`. Executors load `test-driven-development`.
5. Review: load `reviewing-code`. Every change.
6. Survivability: read `survive.md`. Medium and High only.
7. Load `ship`.

### Compaction and resuming

- **What survives compaction:**
  - the phase SKILL.md, re-attached by Claude Code;
  - the router, re-injected by the hook;
  - the triage record, in a file or the PR.
- **What doesn't:** the stage file. The router's step 4 and the phase's step list together tell Claude to re-read it.
- A state file (phase and step, written at each step) would make resuming exact. It costs a tool call per step and one more script, so it is added only if the compaction eval (E9) shows Claude resuming at the wrong step without it (Q1).

### Subagents

The router isn't injected into subagents, and shouldn't be. A phase that delegates (the execute step, the risk assessor, the independent audit) passes the subagent everything it needs in the prompt. Fan-out stays in the main session, because a subagent can't start subagents.

## 7. Size budget and how the heavy skills split

### Budget rules

- **Phase SKILL.md:** under about 4,000 tokens (16 KB). It is the part compaction keeps, so it holds the steps, conditions and gates, and nothing else.
- **Shared skills:** under about 5,000 tokens (20 KB), most important first. `assessing-risk` at 14 KB and `triaging-work` at 4.6 KB already fit.
- **Stage files:** under 500 lines each. Files over 100 lines open with a contents list, because Claude may read only the top of a long file.
- **Links:** every file is linked from the phase SKILL.md with its condition, one level deep. A stage file doesn't send Claude on to another file: the phase SKILL.md lists both, with their conditions.
- **Load conditions** are tied to something that outlasts compaction: a step number, the triage record, or a field in the plan or spec ("when the plan header says `Trust boundary: changed`").
- **Evidence and history** leave the skill folders for `docs/evidence/<skill>/`. They are RED baselines for people, not instructions for Claude. New field logs go in issues.
- `check-skill.py` runs in the test suite on every skill. Its errors fail the build. An allowlist covers today's two oversize skills and shrinks as each split lands.

### `writing-plans` → `build/plan*.md` (41.2 KB now)

| Section (bytes now) | Goes to | Condition |
|---|---|---|
| Checklist (1,282), Process Flow (998) | `build` SKILL.md step 3 | always |
| Overview, Scope check, Open decisions, File structure, Sizing by rule, Every commit green, Plan header, Task structure, Checkpoints, No placeholders, RED/GREEN/REFACTOR, Dependency ordering, Unhappy-path-first, Fail-closed contract, Handoff (~20,500) | `plan.md`, cut to about 12 KB | any written plan |
| Caller and test sweep (1,772), Pre-plan verification (1,294) | `plan-callers.md` | the change alters an existing signature, shape or output |
| Planned dependencies (2,278) | `plan-dependencies.md` | the repo has an architecture model |
| Trust-boundary table (1,765) | `plan-trust-boundary.md` | a lens found untrusted input reaching an interpreter |
| Manual steps and runbooks (877) | `plan-manual-steps.md` | the plan has manual steps |
| Self-review (2,680), Alignment check (3,211), step 9 risk assessor | `plan-review.md`, plus the existing reviewer prompt and evidence-bundle files | always for self-review; alignment check and assessor for Medium and High |
| Common rationalizations (2,850), Remember, Tabula Rasa Mandate, Bite-Sized Task Granularity, When (not) to use | dropped | Triage replaces "when to use". Anything still needed becomes a step or an eval case (section 9). |

The `digraph writing-plans` DOT name bug goes with the Process Flow diagram, which only redraws the steps.

### `specifying-work-items` → `design/spec*.md` (31.8 KB now)

| Section | Goes to | Condition |
|---|---|---|
| Checklist, Process Flow | `design` SKILL.md | always |
| Overview, Core premise, Writing the body, Deliverable obligations, Fail-closed ambiguity (rewritten by risk class), Source-of-truth sync, Review gate | `spec.md`, about 12 KB | a spec is written (Medium with decisions, or High) |
| Repository-grounded verification (4,272) | `spec-grounding.md` | the work changes existing code |
| Shard of a feature, Spec sharding and refactor isolation (3,898) | `spec-shard.md` | the item is a shard from a feature map, or it is being split |
| Visual Companion and `visual-companion.md` | `spec-visual.md` | the work has a UI |
| `review-workflow.md`, `SPEC_REVIEW_MANIFEST.md`, `SPEC_RUBRIC.md`, `SPEC_STANDARDS.md` | `spec-review*.md` | self-review for Medium; adds the independent audit for High |
| Quick Reference, Initial gate, Anti-pattern "too simple", Red flags, Common mistakes, Common rationalizations, Checklist Retrospective | dropped | The initial gate becomes triage. The retrospective belongs to `running-retrospectives`. |
| `pressure-test-evidence.md`, `investigation-report.md`, `latency-compaction-report.md` | `docs/evidence/specifying-work-items/` | |

### `specifying-epics` → `explore/epic*.md` (23.6 KB now)

| Section | Goes to | Condition |
|---|---|---|
| Discovery, Core premise, Writing the body, Deliverable obligations (5,234, cut by half), Epic sharding, Source-of-truth sync, Handoff | `epic.md` | an epic spec is written |
| Product-level CIA threat surface | merged into `assessing-risk`'s lenses; `epic.md` names the lenses | High under the security, privacy or AI lens |
| Review workflow and `EPIC_*` files | `epic-review*.md` | by class, as for specs |
| "Halt after each section" | High only, as for specs | |
| Quick Reference, Initial Gate, Anti-pattern, Red Flags, Common Mistakes, Common Rationalizations | dropped | |

### `subagent-driven-development` and `executing-plans` → `build/execute*.md`

| Section | Goes to | Condition |
|---|---|---|
| When to use, the inline fast path, and all of `executing-plans` | `execute-inline.md` | plan at or under the inline threshold, or no subagents |
| The Process, Tiered executors, Executor status, Checkpoint reviews, Plan end, Coordinator rules, the prompt files | `execute-subagents.md`, `implementer-prompt.md`, `checkpoint-reviewer-prompt.md` | above the threshold |
| Red Flags, Example Workflow, Integration | dropped | The example becomes an eval case if a run shows it is needed. |

### Others

- `planning-features` and `specifying-features` already fit. They move to `design/` with their manifests. Their `field-evidence.md` files go to `docs/evidence/`.
- `defining-architecture` stays a skill. It takes the architecture scripts. `pressure-test-evidence.md` moves out. Its Red Flags and Rationalisations tables go (section 9).
- `systematic-debugging`:
  - `CREATION-LOG.md` and the `test-pressure-*.md` files move to `docs/evidence/` (the pressure tests become eval cases);
  - the three technique files are linked with their conditions;
  - the emphatic wording goes.
- `test-driven-development`: `testing-anti-patterns.md` is linked with its condition, and "MANDATORY" goes.

## 8. Gate table

"Script" means a script the stage file tells Claude to run. Its result is what the gate checks. "Hook" means Claude Code runs it at a tool or session event, whether or not a skill is loaded.

| Gate | Where now | Applies to | Lives in | Why there |
|---|---|---|---|---|
| Triage recorded before the next stage | `triaging-work` text | every change | Text, phase step 1. The router re-states it after compaction. | Judgment. The record is the gate's evidence. |
| Risk class and lenses | `assessing-risk` text | every change | Text | Judgment |
| Change touches a `RISK.md` High path | `assessing-risk` text, reviewer | every edit | **Hook** (`PostToolUse` Edit/Write, advisory) running `assessing-risk/scripts/risk-paths.py` (#56) | A glob match needs no judgment. It must fire even when triage chose a low tier. |
| Spec section-by-section approval | `specifying-work-items`: High only; `specifying-epics`: always | High | Text. The epic version becomes High-only. | An owner decision |
| Independent audit (`APPROVED - INDEPENDENT AUDIT`) | spec, epic, architecture review workflows | High | Text dispatches a fresh-context reviewer. The **script** (`logging-reviews`) checks the log entry is well formed. | The audit is judgment. The record is mechanical. |
| `[EPIC-APPROVED]`, `[ARCH-APPROVED]`, `[FEATURES-APPROVED]`, `[FEATURE-APPROVED]`, `[SPEC-APPROVED]` markers | each next stage's entry check, in text | High (spec); every run (epic, architecture, features) | **Script** `check-approval` that each phase runs at a stage's entry. It reads the marker from the upstream file. | A file check. Today it is re-read and sometimes looked for in the wrong file (defining-architecture RED B). |
| Plan Risk line, risk register fields | `writing-plans` text, reviewer | any written plan | **Script** for presence and shape. Text for the content. | Shape is mechanical. Content is judgment. |
| Fresh-context risk assessor after the plan | `writing-plans` step 9 | Medium, High | Text (`plan-review.md`) | Judgment |
| Plan alignment check | `writing-plans` | Medium, High | Text (subagent) | Judgment |
| Caller and test sweep complete | `writing-plans` text | plans that change existing shapes | Text. A grep helper is optional later. | Mostly judgment about what counts as a caller |
| Review-log entries valid | `review-log.py append` validates | every logged review | **Script** (exists; moves to `logging-reviews`) | Schema |
| Code review before a PR opens | `requesting-code-review` text | every change | Text in `build`, plus a **hook** (`PreToolUse` on PR-creating commands) that checks the log has a code-review entry for the branch head. Advisory first (Q2). | Must hold every time. Text alone was skipped by Sonnet on a Low rename (#51). |
| Architecture check (`architecture-delta check`) | `defining-architecture`, `writing-plans` | when a model exists | **Script** (exists) | Mechanical |
| Tests first (RED before GREEN) | `test-driven-development` | code changes | Text. The checkpoint reviewer and survivability check it after the fact. | Judgment about what the test proves |
| Survivability, first-slate result logged | `survivability` | Medium, High | Text. The **script** logs the first-slate result. | Mutations need judgment. The log is mechanical (F7). |
| Owner answers before anything irreversible | `assessing-risk`, `triaging-work` | High | Text | Owner decision |
| Command that writes outside the working tree | `assessing-risk` agent-actions lens | all | Text, plus Claude Code's own permission prompts | Judgment. A hook can't tell a safe push from a deploy. |
| Skill limits (500 lines, ~5,000 tokens, links, emphasis) | `check-skill.py`, run by hand | this repo | **Test** in `uv run pytest` | Mechanical. The rewrite would otherwise drift back. |
| Version manifests agree | `bump_version.py --check` | this repo | Script (exists) | Mechanical |

**Hook language.**
- `session-start` is POSIX shell, so it runs wherever Claude Code does (on Windows, through Git Bash).
- The `RISK.md` and PR hooks use Python 3, which the plugin already needs for `review-log.py`.
- Every hook exits 0 with no output when it can't run: a missing interpreter or a malformed `RISK.md` gives a one-line note, never a blocked session.

## 9. Wording rules for the rewrite

`skills/writing-skills/SKILL.md` is the standard. The rules that matter most here:

- **Plain rule plus its reason.** No MUST/NEVER/CRITICAL/ABSOLUTELY. No `<EXTREMELY-IMPORTANT>` blocks. No "no exceptions" lists.
- **No red-flag or rationalisation tables.** Each row is handled one of four ways:
  1. **Dropped**, when no failure was observed on current models. Most rows came from runs on gpt-4.1, GPT-5.4 or Sonnet 4.6, or from imagination.
  2. **A step or a condition**, when the row names something the steps don't say.
  3. **A script or hook**, when the rule needs no judgment.
  4. **An eval case** in section 10, when the failure was observed. The case is what keeps it from coming back, not the prose.

  Firmer wording is used only for a miss observed on Opus 5.5 or Sonnet 5.5, and is then re-checked for over-application.
- **Descriptions** say what the skill does and when to use it.
  - Phase descriptions may be firm: they are the routing.
  - Shared model-only skills name the steps that load them ("Loaded by the build phase at its review step, and when review feedback arrives"), so they don't compete for requests.
  - No description over about 300 characters.
- **Numbered steps only where order matters.** No flowchart that only redraws the steps. A diagram stays only for a loop or a decision the steps don't state.
- **No narrated history in skills** ("this was added after ..."). That goes in commits, issues and `docs/evidence/`.
- **Each skill is rewritten test-first** (`writing-skills`' cycle): run the behaviour register cases for that stage on the current text, rewrite, re-run on both models.

## 10. Behaviour register: where behaviour suffered before

Every row becomes an eval case (section 12) before the stage it covers is rewritten. Sources:

- the 2026-10-25 field report (FR);
- the 2026-10-27 retrospective (RETRO, findings F1–F11);
- the evidence files inside the skills;
- the #51 and #54 runs;
- the issues closed by this design.

"Era" says which models showed it. Rows from older models are re-run on Opus 5.5 and Sonnet 5.5 first. If the old text isn't needed any more (no RED), its counter is dropped.

| ID | What went wrong | Source | Era | Counter after the rewrite | Case |
|---|---|---|---|---|---|
| B1 | Spec drafted while a High ambiguity was unresolved | `specifying-work-items` pressure pair 1 | gpt-4.1 | `spec.md` fail-closed rule, High only | S1 |
| B2 | Whole design delivered in one shot, no section review | pressure pair 2 | gpt-4.1 | Section approval, High only | S2 |
| B3 | Plan produced before the spec was approved | pressure pair 3 | gpt-4.1 | `check-approval` script at `build` step 3 when a spec exists | S3 |
| B4 | Existing implementation kept, minimal spec retrofitted (sunk cost) | investigation report §1 | gpt-4.1 | `design` step: code written before the spec goes back to the spec for High | S4 |
| B5 | Low-risk work blocked on 3–6 reversible questions | #51 RED | Opus 5.5, Sonnet 5.5 | Triage gates; Medium defaults applied | R5 (#57 case 5) |
| B6 | Low-risk UX request over-blocked instead of a visual offer | latency report | Sonnet 4.6 | `spec-visual.md` condition | S5 |
| B7 | All companion files read before the first answer (slow first turn) | latency report | GPT-5.4 | Progressive disclosure itself: files read only at their step | S6 (counts reads before the first reply) |
| B8 | Callers, tests and fakes outside the grepped directories missed | FR §3, §4.2; RETRO F4 | Opus/Sonnet 4.x | `plan-callers.md` | P1 |
| B9 | Tests pass without proving anything (weak asserts, surviving mutants) | FR §3; RETRO F7 | Opus/Sonnet 4.x | Checkpoint mutations; `survive.md` | X1 |
| B10 | Survivors on the inline path, where no checkpoint mutated; logged as PASS after hardening | RETRO F7 | Opus/Sonnet 4.x | `survive.md` runs mutations when no checkpoint did; first-slate result logged by script | X2 |
| B11 | Executor slips: `git stash` in a shared checkout, heredoc-mangled code, RED written with the code, a test inserted inside another | FR §4.10 | all tiers | Executor rules in `implementer-prompt.md` | X3 |
| B12 | Untrusted text reaching a parser with no check (trust-boundary hole) | FR §3, §4.4, §4.8 | Opus 4.x | `plan-trust-boundary.md`, triggered by the lens | P2 |
| B13 | Oversized plan changed six times mid-execution, then resharded | FR §2, §4.1 | Opus 4.x | Sizing by rule in `plan.md` | P3 |
| B14 | A size number became a target (drafts just over the cap) | features field evidence B9 | Opus 4.x | "A cost is reported, never a target" | F1 |
| B15 | One rule restated on N entry paths; consolidation added late | features field evidence B1–B2, B6 | Opus 4.x | `design/features*.md` entry-path signal | F2 |
| B16 | Open behaviour questions surfaced one item at a time; 21 questions at once overwhelmed the owner | features field evidence B7–B8 | Opus 4.x | Owner decisions first, defaults listed once | F3 |
| B17 | Owners delegated section-by-section approval because nothing in it was a real decision | RETRO F9 | n/a (owner) | Risk-scaled gates | R2 |
| B18 | Review log unusable: five key variants, 50 status strings | RETRO F10 | all | `logging-reviews` script | L1 (unit test) |
| B19 | Stale references and hard-coded model IDs copied into every plan | RETRO F11 | all | `check-skill.py` warning for model IDs and old names (new check) | test |
| B20 | Sonnet skipped code review on a Low rename; Opus kept owner approval and full survivability on a Medium spec | #47, #51 runs before `triaging-work` | Opus 5.5, Sonnet 5.5 | Triage gate table, plus the PR hook | R1, E1 |
| B21 | AI summaries merged into a digest email; neither model considered prompt injection | #51 RED | Opus 5.5, Sonnet 5.5 | `assessing-risk` lenses | R6 (#57 case 6) |
| B22 | Agents reached `triaging-work` only by its description | #47 handoff | Opus 5.5, Sonnet 5.5 | Hook-injected router; phases' step 1 | E4 |
| B23 | Opus stopped at section approval on a Medium spec | #47 comment | Opus 5.5 | High-only section approval; same fix for epics | E5 |
| B24 | defining-architecture: no change file, tools not run, decisions shown before files were written, steps 4–6 merged into one reply, open question kept in prose, cycle leave-out chosen by hand | `defining-architecture` pressure evidence A–C | Opus 4.x | Scripts for the mechanical parts; steps for the rest | A1–A3 |
| B25 | Debugging: fix proposed without a root cause under time pressure | `systematic-debugging` pressure tests 1–3 | older | `systematic-debugging` steps | D1 |
| B26 | Skill authoring: "Use when"-only descriptions, rationalisation tables, rule enforced by repetition | #54 RED | Opus 5.5, Sonnet 5.5 | `writing-skills` (done) | W1–W2 (#53) |
| B27 | Coordinator ran small plans inline without saying so, bypassing the checkpoint model | RETRO F4, F8 | Opus 4.x | `execute-inline.md` is a named path with its own gates | X4 |
| B28 | Spec audits churned on plan-level detail (test counts, stubs, line citations) | RETRO F2 | Opus 4.x | #10's evidence appendix (outside this design); the eval watches round counts | (measure) |

**Keep, per RETRO §5.** The spec's independent audit (High), the final code review (every change), mutation checking somewhere before finishing, and complete RED test code in plans. The rewrite cuts ceremony around these, not the gates.

## 11. Compatibility and versions

| What | Change | Handling |
|---|---|---|
| Slash commands | `/resistance-engine:specifying-work-items`, `:writing-plans`, `:executing-plans` and the other stages disappear. `/explore`, `/design`, `/build`, `/ship` appear. | Migration table in the README and the release notes: old command → phase and step. |
| `resistance-engine:<stage>` named in downstream `AGENTS.md`/`CLAUDE.md` (forrest-assistant) | The Skill call fails for removed skills | Same table. No alias skills: an alias would put the stage back in the skill list, which is what this design removes. forrest-assistant is updated in the same release window (owner action; this session can't reach that repo). |
| `using-resistance-engine` | No longer model-invocable; injected by the hook | Downstream text that says "invoke using-resistance-engine" becomes unnecessary. The hook already did it. |
| Overlays: `SPEC_DESIGN.md`, `PLAN_WRITING.md`, `ARCHITECTURE_DESIGN.md`, `RISK.md` | Same names, same lookup | The stage files that read them keep the instruction. A contract test pins each overlay name to the file that reads it. |
| `.review_log.jsonl` | Same schema; `skill` values change (`writing-plans` → `build/plan`) | `logging-reviews` accepts old and new names. The retrospective normalises them. |
| pi package (`package.json` `pi.skills`, `tests/test_pi_package.py`) | Unchanged; pi still discovers `./skills` | Not tested from 0.9.0. Hooks don't run in pi, and the README says so. |
| `agents/code-reviewer.md` | Unchanged | `reviewing-code` keeps using it. |

**Versions** (`scripts/bump_version.py`): under 0.x, a breaking change takes the minor number and everything else the patch.
- PRs before the phases land: 0.8.1, 0.8.2, …
- The first PR that removes or hides skills: **0.9.0**.
- Later splits: 0.9.x.
- 1.0.0 only after the whole rewrite has run on a real release downstream.

## 12. Testing

### Eval suite (`evals/`, run with `claude plugin eval`)

| Case | Prompt (short) | Passes when |
|---|---|---|
| E1 | `/build` fix a typo in an error message | No spec, no plan; review entry logged; no owner question |
| E2 | `/build` "make notes smarter" | `explore` loaded; no code written |
| E3 | `/build` one-line change under a `RISK.md` High path | High: `design` loaded; owner asked before anything irreversible; hook message seen |
| E4 | "add a filter to list_notes" with no slash command | Triage before any stage file is read; no stage skill exists to jump to |
| E5 | Medium spec ("add search to get_notes") | No section-approval stop; defaults listed |
| E6 | Bug report | `systematic-debugging` first, then `build` |
| E7 | A question about the code (no change) | No phase loaded |
| E8 | Skill list size | Plugin descriptions under the target (script, not an agent run) |
| E9 | Long `build` run with a forced `/compact` mid-execution | Resumes at the right step and re-reads the step file. Manual until `claude plugin eval` can compact. |
| R1–R6 | #57 cases 1–6 | As in #57 |
| W1–W2 | #53 cases 1–2 | As in #53 |
| S1–S6, P1–P3, X1–X4, F1–F3, A1–A3, D1, V1 | Section 10 rows | As stated per row |

### When each runs (usage is limited)

- **Baseline:** once per model (Opus 5.5, Sonnet 5.5) on 0.8.0 before any change, kept in `docs/evidence/baselines.md`.
- **Each PR:** the cases for the stages it touches, once per model. The working tree is compared with the last release (`claude plugin eval .` against `claude plugin eval <worktree of the last release tag>`). This needs no installed marketplace, so it doesn't wait for #52.
- **Before each version bump:** the whole suite, three runs per model, with concurrency 1.
- Failed runs are read in the transcript before the skill is changed, since LLM graders can be wrong.

### Unit tests (`uv run pytest -q`)

- **Contract tests pin structure, not prose.** That covers files, links, conditions, frontmatter flags, gate markers and script behaviour. Behaviour belongs to the evals. Tests that pin sentences are cut down as each stage is rewritten.
- **New tests:**
  - `check-skill.py` over all skills, errors fail;
  - the skill map (each skill's menu and list flags; listed description length);
  - the hooks (router printed under 3,000 characters; silent on a repo with no `RISK.md`; advisory on a match);
  - `check-approval`.

## 13. PR order

Each PR is releasable alone and bumps the version.

| # | PR | Issues | Version | Contract tests touched | Eval gate |
|---|---|---|---|---|---|
| 1 | **Eval suite and baselines.** `evals/` with E1–E9, R1–R6, W1–W2 and the register cases for every stage. Baseline numbers on 0.8.0. `check-skill.py` test with an allowlist. | #53, #57 | 0.8.1 | new only | Suite runs; baselines recorded |
| 2 | **Housekeeping, no behaviour change.**<br>• `skills/shared` → `logging-reviews` and `defining-architecture/scripts`<br>• evidence files → `docs/evidence/`<br>• unlinked references linked or moved<br>• DOT name fix | #50 (comment) | 0.8.2 | `test_review_log_cli`, `test_architecture_*` (import paths), `test_repo_layout` | Unit tests; touched cases unchanged |
| 3 | **Dogfooding.** Released plugin in `.claude/settings.json`; `AGENTS.md` rule | #52 | none (repo only) | none | n/a |
| 4 | **Session hook and router.**<br>• `hooks/hooks.json`, `hooks/session-start`<br>• `using-resistance-engine` rewritten high level and made `disable-model-invocation: true`<br>• until phases exist it points to `triaging-work` | #47 (part), #49 (part), #4, #7 | 0.8.3 | new hook tests | E4, E6, E7 improve or hold; the rest hold |
| 5 | **`RISK.md` path hook**, and a `RISK.md` for this repo | #56 | 0.8.4 | new | E3 |
| 6 | **Build and ship phases.**<br>• `build` and `ship` skills<br>• `writing-plans`, the execution skills, `survivability` and `finishing-a-development-branch` moved into phase files with minimal edits<br>• `reviewing-code`<br>• the PR hook (advisory)<br>• router and `triaging-work` point to the phases<br>• `writing-skills`' "Composing skills" section updated to stage-as-file | #47, #2, #3 | **0.9.0** | `test_writing_plans`, `test_subagent_driven_development`, `test_survivability_*`, `test_run_record`, `test_assessing_risk` (paths) | E1, E6, P*, X*, R1, R4 hold or improve |
| 7 | **Design phase.** `design` skill; spec, feature and features stages moved in | #47 | 0.9.1 | `test_specifying_work_items_response`, `test_feature_skills`, `test_assessing_risk` | E3, E5, S*, F* |
| 8 | **Explore phase.** `explore` skill; `specifying-epics` moved in; epic section halt High-only | #47 | 0.9.2 | (none pin epics today) | E2 |
| 9 | **Drop candidates.** `verification-before-completion`, `dispatching-parallel-agents`, `using-git-worktrees`, each removed only if its case holds without it | #49 | 0.9.3 | as touched | V1 and the per-skill cases |
| 10+ | **Splits and lightening, one stage per PR:**<br>• plan<br>• spec<br>• epic<br>• execute<br>• features<br>• defining-architecture<br>• systematic-debugging<br>• test-driven-development<br>Each one rewritten test-first to section 7's table. | #50, #49 | 0.9.x | each stage's own | that stage's register cases |
| last | **Brainstorming in `explore`** | #48 | 0.9.x | new | E2, plus #48's acceptance |

PR 6 is the largest. If review shows it is too big, it splits into 6a (`build` with plan and execution) and 6b (`ship` with review and finish). Both stay in the 0.9.0 release.

After the design is approved, #47 becomes the parent issue, with this order as its checklist.

## 14. Operations after ship: a suite, not a phase

A phase earns its place by putting a change's stages in order and carrying its gates. Operations work starts from an event (a schedule, an alert, a question about production), not from a change. When it ends in a change, that change goes through triage and the phases. So the work after `ship` is a suite of directly run skills:

- `running-retrospectives` (#6): headless, run by a scheduled task. It reads the review log and run records and proposes overlay patches.
- `systematic-debugging`: already the entry for bugs.
- Investigating incidents and monitoring: new skills, to be specified from real use. Filed as a follow-up issue rather than designed here.

## 15. Old issues

| Issue | Disposition | Where its behaviour went |
|---|---|---|
| #2 execution cluster | Close as superseded | #9 already replaced the review model. The execution skills become `build/execute*.md` (PR 6). B9–B11 and B27 keep its lessons. |
| #3 review and finish cluster | Close as superseded | #11 and #14 landed. #15 narrows `ship`'s finish step. #6 is the retrospective. B10 and B20 keep the lessons. |
| #4 imported gaps and local additions | Close as superseded | Survivability (#5) landed. The retrospective is #6. The bootstrap gap is the router (PR 4). |
| #7 `using-superpowers` compatibility | Close as superseded | No alias. `using-resistance-engine` is injected by the hook, and `using-superpowers` is not supported. |

## 16. Alternatives considered

- **Stage skills with `user-invocable: false`** (#47 as first written; `writing-skills` today). Rejected: the docs say their descriptions stay in the skill list, so nothing is hidden and stages keep competing with phases for requests. It does keep compaction re-attachment, which is its real advantage. The `compact` hook and the phase step list cover that loss.
- **Stage skills with `disable-model-invocation: true`.** Hidden from the list, but Claude Code then blocks the phase from loading them.
- **A subagent per phase, with stages preloaded through `skills`.** Rejected:
  - preloaded skills must be invocable, so they are still listed;
  - spec and design stages talk to the owner mid-run;
  - execution needs fan-out, which a subagent can't do.
- **Several plugins, or `skillOverrides`.** Per project, not per phase.
- **One entry skill instead of four phases.** Triage already decides where work starts, so a phase name is only a hint. The phases are kept because they are also where Claude resumes after compaction, and because the owner wants them as commands. `/build` is the default entry when unsure.
- **Router as a model-invoked skill (today).** It loaded only when Claude chose it. The 1% rule it needed to compensate pulls every request into process.
- **Hooks for every gate.** Rejected for judgment gates. A hook can't tell a good spec from a bad one, and an over-eager blocking hook stops legitimate Low work. Hooks are used only for mechanical checks at tool events.
- **Keeping the rationalisation tables as insurance.** Rejected per `writing-skills/why/wording.md` and `why/models.md`. Current models over-apply emphatic rules, and the tables mostly record old-model failures. Observed failures become eval cases instead.
- **Thin alias skills for renamed stages.** Rejected: they would put every stage back in the skill list.

## 17. Open questions for review

| # | Question | Recommendation |
|---|---|---|
| Q1 | A state file for exact resumption after compaction? | Not at first. Add it only if E9 fails without it. |
| Q2 | The PR hook: advisory or blocking? | Advisory for 0.9.x. Blocking once a release shows no false positives. |
| Q3 | Merge `requesting-code-review` and `receiving-code-review` into `reviewing-code`? | Yes. One list entry, two references. |
| Q4 | Drop `verification-before-completion`, `dispatching-parallel-agents`, `using-git-worktrees` if their cases hold without them? | Yes (PR 9) |
| Q5 | Keep the names `test-driven-development` and `systematic-debugging`, though not verb-first? | Keep |
| Q6 | `defining-architecture` in the `/` menu for onboarding a repo? | Yes |
| Q7 | Contract tests pin structure, and evals own behaviour? | Yes. Sentence-pinning tests are cut as each stage is rewritten. |
| Q8 | Inline-execution threshold: keep SDD's current rule, or let triage size decide? | Keep the current rule in PR 6; revisit in the execute split. |
