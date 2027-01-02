# Skill architecture: phases, contexts, gates and the rewrite order

Status: for review (issue #47). All open questions answered 2026-12-05. Design only: no skill changes in this PR.
Covers #47, #48, #49, #50, #52, #53, #56, #57, #6 and #15, and supersedes #2, #3, #4 and #7.

## Contents

1. [Decisions already taken](#1-decisions-already-taken)
2. [The problem in numbers](#2-the-problem-in-numbers)
3. [What Claude Code offers](#3-what-claude-code-offers)
4. [The design in one page](#4-the-design-in-one-page)
5. [Skill map](#5-skill-map)
6. [Routing: the session hook, the router, phases and triage](#6-routing-the-session-hook-the-router-phases-and-triage)
7. [Contexts: where each part of the work runs](#7-contexts-where-each-part-of-the-work-runs)
8. [Child sessions: an orchestration mode](#8-child-sessions-an-orchestration-mode)
9. [Size budget and how the heavy skills split](#9-size-budget-and-how-the-heavy-skills-split)
10. [Gate table](#10-gate-table)
11. [Run capture and retrospectives](#11-run-capture-and-retrospectives)
12. [Wording rules for the rewrite](#12-wording-rules-for-the-rewrite)
13. [Behaviour register: where behaviour suffered before](#13-behaviour-register-where-behaviour-suffered-before)
14. [Compatibility and versions](#14-compatibility-and-versions)
15. [Testing](#15-testing)
16. [PR order](#16-pr-order)
17. [Operations after ship: a suite, not a phase](#17-operations-after-ship-a-suite-not-a-phase)
18. [Old issues](#18-old-issues)
19. [Alternatives considered](#19-alternatives-considered)
20. [Open questions for review](#20-open-questions-for-review)

## 1. Decisions already taken

From the owner, 2026-12-04 and 2026-12-05:

- **Four phase skills** that people call: `explore`, `design`, `build`, `ship`. Each triages first.
- **A `SessionStart` hook** injects a high-level router that points only to the phases.
- **Rewrite rather than patch.** `writing-skills` (#54) is the standard, and chaff is cut. Every place where behaviour was seen to suffer is kept as an eval case (section 13).
- **Fresh contexts where they pay.** Parts of the spec stage run in fresh contexts, not in the main conversation.
- **Cheap check before expensive check.** Self-review uses cached context, so it runs first; the independent review follows. Self-review runs in a conversation fork, so its working stays out of the main context.
- **Every spec gets an independent review**, Medium included. The reviewer's model follows the risk class: Opus for High and for the Medium work-item spec audit and plan review, Sonnet for Medium epic, architecture and feature audits (section 7).
- **Child sessions.** Claude can create interactive child sessions from a parent orchestrator. The design uses them where a subagent isn't enough (section 8). **A work item runs in one session by default. Its later phases run in child sessions only on the owner's yes, which Claude asks for when the session that wrote the spec is already large** (#206 D1–D4, owner, 2026-12-31). From 2026-12-20 they were the default for Medium and High work in the cloud (#63 D5); E11 measured that at about twice the cost of one session on a small item. The hold of 2026-12-05, which waited for #52 to show the plugin loads there, ended with #63: each phase session checks for the plugin first and stops without it.
- **A `configure` skill** sets a repo up with settings and defaults, and doubles as the migration tool for renamed skills (section 5, "Repo setup").
- **Run capture after every skill use, with a separate retrospective skill** that analyses the captures (section 11).
- **Claude Code is the only target for now.** Hooks are acceptable as the trigger for a gate. pi, Copilot and Gemini aren't tested.
- **Versions:** 0.9.0 for the first breaking change, with several releases before the rewrite is finished.
- **Evals** use the built-in sessions and subagents, on the owner's subscription with no API key. Usage is limited, so runs are budgeted (section 15).
- **#2, #3, #4 and #7 are closed as superseded** (section 18).
- **Operations work after `ship`** is a suite of skills, not a phase (section 17).

**Reversed by #144 (owner confirmed direction 2026-12-12, decisions 2026-12-15).** Plans become design documents. The sections below keep the earlier text, marked where it no longer holds:

- **Complete code in plans, for cheap executors** (RETRO §5, section 5 and section 13's "Keep" list) is reversed. A plan holds the approach and its decisions with reasons, tasks as outcomes with the acceptance criteria they cover, callers, and checkpoint groups; exact text only where it is the contract. Plans had grown to 40–76% code, and reviewing that code found plan defects, not bugs.
- **Strict test-first** (Q5; the RED rules in `executing-plans`' implementer prompt and `writing-plans/references/testing.md`) and "fails on the base commit" are reversed. Code and tests are written in any order and committed forward only; must-not-change tests still come first and pass on today's code. Each checkpoint finds weak tests instead: it breaks the changed code (assertion failures only, targeted faults where the tool's miss), gives every surviving fault a test or a recorded reason, and a fresh reviewer reads the tests against the acceptance criteria. The owner's other testing rules stay: when not to write a test, the refactor step, removing unneeded tests.
- **A self-review before every independent review** (2026-12-05, "Cheap check before expensive check" above) is reversed for plans: `check-plan.py` checks what a script can, and Medium and High keep one forked pass, no looping. The separate alignment audit is dropped.
- **One executor per task with tiers, and the inline threshold of three tasks,** are reversed: one executor per checkpoint group; a one-group plan with no trust-boundary change runs inline.
- **Survivability:** a fault a checkpoint accepted with a recorded reason counts as covered (owner, 2026-12-15), and code review judges every such reason.

**Reversed by #162 (owner, 2026-12-15).** The work-item spec holds intent; the design is the plan document. Its decisions are in `docs/plans/2026-12-15-162-intent-above-design.md` (D1–D24). The sections below keep the earlier text, marked where it no longer holds:

- **Section-by-section approval of a High spec** (section 10's row, section 9's `specifying-work-items` notes) is reversed. A High spec still stops after the assumptions surface for the High questions; the rest of the intent is written in one pass and the owner approves it once.
- **Work-item spec audit rounds until clean, with a circuit breaker** (the work-item `audit.md`'s "Same auditor across rounds" and circuit breaker after three failed audits) are reversed for work-item specs; the epic audit keeps its rounds. One round: only blocking findings that touch intent or the High shard's contract go back, the same auditor confirms the fixes once, and every other finding becomes a known issue (`K<n>`) that the design must name (`check-plan.py --spec`).
- **The full CIA pillars at High** in the work-item spec (the template's `## Threat Model (CIA)`, with repository proof of each pillar's defence in the spec) are reversed. The threat model is sized to the attacker: who it is, the controls already in place, the gaps they leave. Each gap's control and test are in the design. Epics keep CIA.
- **Repository-grounded verification of code-level grounding in the spec** (signatures, schema fields, configuration, dependencies; section 9's table) is reversed. The spec carries capability grounding; code-level grounding is the design's (`writing-plans` step 2). Mechanics and trust-rule places moved to the design too.
- **The shard step ran only on a trigger** is reversed. It always runs, writes a `**Shards:**` line that `check-spec.py` requires, and adds size and mixed-risk triggers; the High part is its own shard, goes first and owns the interface contract. A second design document for one spec is a missed shard (`check-plan.py`).
- **Every plan-time High decision went back to the spec, because a High design decision amended the spec,** is reversed. Only a decision that changes behaviour amends it. A can't-undo, risk-accepting or cross-cutting decision is the owner's, signed off in the design, and raises the plan's Risk line; a cross-cutting one also becomes a `defining-architecture` record.
- **Every High change stopped for a spec before any code, bug fixes included,** is reversed for one kind of work (#199, owner, 2026-12-26). A High bug fix that only restores intended behaviour takes the **High fix route** (`triaging-work`'s `high-fix.md`): seven conditions, one session, the fix prepared and reviewed on a branch, then the owner's approval of that commit, logged as `OWNER_APPROVAL`, in place of `[SPEC-APPROVED]`. The old rule left a live fault unfixed: in E6, 0 of 6 runs on 0.26.0 wrote the fix. A flaw someone could exploit is also **held**: nothing about it is pushed or posted to a repository that isn't private until the owner says where it goes (`assessing-risk`'s `held-flaws.md`). Both rest on the skills' text; no script blocks a push or a merge.
- **Skill text only grows** is reversed by rule: a new rule deletes what it replaces, and the PR names what each added rule removed (`writing-skills`).
- **The spec's risk register, threat-model controls and evidence** (owner, 2026-12-16, D22–D24) move to the design document. The spec keeps who could be harmed and how, what must never happen and the accepted risks; the spec-time `risk-assessor` (#142) stays, aimed at risks that change the intent; a risk closed by existing code keeps its evidence in `## Closed risks`, since it sets the class before any design exists.

## 2. The problem in numbers

Measured on `main` at 0.8.0 (`python3 skills/writing-skills/scripts/check-skill.py skills/*/`, `wc -c`):

- **21 skills, all in Claude's skill list on every turn, 19 of them also in the `/` menu.** Their descriptions total about 4,850 characters, whatever the work.
- **Stage skills route themselves.** `specifying-work-items`' description says "You MUST use this before any creative work". The router adds "even a 1% chance ... you ABSOLUTELY MUST". Together they pull most requests into the spec stage, whatever the risk.
- **Nothing loads the router.** There is no `hooks/` folder, so `using-resistance-engine` runs only if Claude picks it. In the #51 runs, agents reached `triaging-work` only from its description.
- **Three skills are over what compaction keeps** (about 5,000 tokens):
  - `writing-plans`: 41,212 bytes (~10,300 tokens, 791 lines);
  - `specifying-work-items`: 31,797 bytes (~7,900 tokens, 523 lines);
  - `specifying-epics`: 23,631 bytes (~5,900 tokens).
- **Chaff:**
  - 51 files inside skills that SKILL.md doesn't link to;
  - 11 of those are evidence or history (`pressure-test-evidence.md`, `investigation-report.md`, `latency-compaction-report.md`, `field-evidence.md`, `CREATION-LOG.md`, `test-pressure-*.md`);
  - red-flag or rationalisation sections in 15 of the 21 SKILL.md files;
  - 35 references reach `skills/shared/` through `../`.
- **Hidden process gates.** `specifying-epics` says "Halt after each section" for every epic. That is the gate Opus stopped at in `specifying-work-items` on a Medium spec, before #51 made it High-only there.
- **Subagents can't start subagents.** So lens fan-out and execution fan-out have to stay in the main session, and so does any review that needs either.

## 3. What Claude Code offers

From the Claude Code docs ([skills](https://code.claude.com/docs/en/skills), [subagents](https://code.claude.com/docs/en/sub-agents), [hooks](https://code.claude.com/docs/en/hooks), [plugins reference](https://code.claude.com/docs/en/plugins-reference)), checked 2026-12-04/05, and `skills/writing-skills/why/loading.md`.

### Loading and the skill list

| Mechanism | Effect |
|---|---|
| `user-invocable: false` | Out of the `/` menu. The description stays in the skill list, and other skills can load it. |
| `disable-model-invocation: true` | User-only. The description leaves the skill list, and Claude Code blocks Claude from loading it. |
| A reference file inside a skill | Never listed. Read when SKILL.md says so. Not re-attached after compaction. |
| Skill list budget | 1% of the context window. Each description plus `when_to_use` is cut at 1,536 characters. When the list overflows, descriptions of the least-invoked skills go first. |
| Compaction | Re-attaches the most recent invocation of each skill, "keeping the first 5,000 tokens of each", within 25,000 tokens shared, most recent first. |
| `SessionStart` hook | Fires on `startup`, `resume`, `clear` and `compact`. Stdout is added to context, capped at 10,000 characters. Plugins ship hooks in `hooks/hooks.json`. |

Hiding a stage's description from the list is possible only by making the stage a file, which loses compaction re-attachment and frontmatter. The list's cost is small, though: about 1,200 tokens today. When it overflows, the stage descriptions are the first to go, and phases load stages by name, so that does no harm. **The real problem is routing, not tokens.** Short descriptions that name the caller, plus a triage check at the start of each stage, fix routing without hiding anything (section 6).

### Contexts

| Context | Sees the conversation | Cost | What returns | Limits |
|---|---|---|---|---|
| Main session | Yes | Already paid | n/a | Compaction |
| **Conversation fork** (Claude starts one, or you with `/subtask`) | Yes: "inherits the entire conversation so far" | "its first request reuses the parent's prompt cache" | "only its final result comes back" | Same model as the parent. "A fork can't spawn further forks." Background. On by default from v2.1.302; off with `CLAUDE_CODE_FORK_SUBAGENT` or a deny rule on `Agent(fork)`. |
| **Subagent** (built-in Explore and general-purpose, or a **plugin agent** in `agents/`) | No | Fresh load | Its final report | Can't start subagents. A plugin agent sets `tools` (read-only possible) and `model`. Its description is in the Agent tool's list, not the skill list. |
| **Skill with `context: fork`** | No: "doesn't see your conversation history" | Fresh load | A summary | `background: false` waits for the result. |
| **Child session** (`create_session`, then `send_message`) | No; starts cold on a branch | Fresh session | Whatever it reports with `send_message`, or what the parent reads with `get_session` and `list_events` | Interactive: the owner can open and talk to it. Can start its own subagents. Can't be more permissive than its parent. Available here through the Claude Code Remote tools; local availability not checked. Loads the plugin only if its environment does (#52). |

## 4. The design in one page

```
SessionStart hook (startup, resume, clear, compact)
  └─ router: the four phases and when each applies; after compaction, reload your phase

/explore  /design  /build  /ship          phase skills: steps, conditions, gates by risk class
    │        │       │       │            step 1 of each: triage if there is no triage record
    ▼        ▼       ▼       ▼
stage skills (model-only, short descriptions, each checks triage first)
  brainstorming  specifying-epics  defining-architecture  planning-features  specifying-features
  specifying-work-items  writing-plans  executing-plans  survivability
shared skills (model-only)
  triaging-work  assessing-risk  reviewing-code  recording-runs
plugin agents (fresh, read-only)
  auditor  risk-assessor  code-reviewer

Run directly: debugging, defining-architecture, writing-skills, running-retrospectives, configure
Contexts: main for owner conversation; fork for self-review; agent for independent review and
          grounding; child sessions for the phases after the spec, on the owner's yes (#63, #206);
          parallel shards and audits needing fan-out later (#187)
```

What changes from today:

- **Routing** goes through the hook-injected router and the four phases. Stage descriptions shrink to name who loads them, and each stage triages first if it was entered directly.
- **Reviews** run cheap first (a fork with cached context), then independent (a fresh read-only agent).
- **Every skill ends by recording the run.** A separate skill analyses the records.
- **Heavy skills split** into a short SKILL.md and conditional references, inside the same skill.

## 5. Skill map

### Rule: when something is its own skill

A stage stays a separate (model-only) skill when **any** of these holds:

1. it runs across many turns, so compaction re-attachment matters;
2. it needs its own frontmatter (`allowed-tools` for its scripts, `context: fork`, `effort`);
3. more than one skill loads it;
4. it has a trigger of its own, such as a person running it, or feedback arriving.

Otherwise it is a reference file of the skill that uses it. Conditional parts of a stage (trust boundary, caller sweep, visual work, sharding) are always references of that stage.

### Skills after the rewrite

| Skill | Role | `/` menu | Loaded by, and at which step | Fresh contexts it uses |
|---|---|---|---|---|
| `using-resistance-engine` | Router text | Yes (to read) | The `SessionStart` hook prints it. `disable-model-invocation: true`, so it isn't in the skill list. | — |
| `explore` | Phase | Yes | Person, router, or triage "Epic or unclear" | — |
| `design` | Phase | Yes | Person, router, or triage "Feature" or "Work item" (Medium/High) | — |
| `build` | Phase | Yes | Person, router, or triage "Small", "Trivial", or a Low work item | a child session per phase after the spec, on the owner's yes (section 8) |
| `ship` | Phase (absorbs `finishing-a-development-branch`) | Yes | `build`'s last step, or the person | — |
| `brainstorming` (#48) | Stage | No | `explore`, when there is more than one direction | — |
| `specifying-epics` | Stage | No | `explore` | fork (self-review), `auditor` |
| `defining-architecture` | Stage, also run directly | Yes | Person (baseline a repo); `design`; `writing-plans` for a model diff | fork, `auditor` |
| `planning-features` | Stage | No | `design`, when an epic has several features | fork, `auditor` |
| `specifying-features` | Stage | No | `design` | fork, `auditor` |
| `specifying-work-items` | Stage | No | `design` | Explore (grounding), `risk-assessor` for High, fork, `auditor` |
| `writing-plans` | Stage | No | `build`, unless Trivial | fork (self-review), `risk-assessor`, plan alignment via `auditor` |
| `executing-plans` (absorbs `subagent-driven-development`) | Stage | No | `build` | executor subagents, checkpoint reviewers; child sessions for parallel shards (section 8, not built: #187) |
| `survivability` | Stage | No | `build`, Medium/High | — |
| `triaging-work` | Shared | No | Step 1 of every phase and stage when there is no triage record; again when a stage finds the class higher | — |
| `assessing-risk` | Shared | No | `triaging-work`; `risk-assessor`; `reviewing-code`; `build` before a command that writes outside the working tree | lens subagents for High with three or more lenses (main session only) |
| `reviewing-code` (merges `requesting-code-review` and `receiving-code-review`) | Shared | No | `build`'s review step; when review feedback arrives | fork (self-check), `code-reviewer` |
| `recording-runs` (new, from `skills/shared`) | Shared | No | The last step of every phase and of every skill run directly; any step that writes a review entry | — |
| `debugging` (renamed from `systematic-debugging`) | Run directly | Yes | Person; triage sends bugs here first. The fix then goes through triage to `build`. | — |
| `writing-skills` | Run directly | Yes | Person, or a session editing a skill | — |
| `running-retrospectives` (#6) | Run directly, operations suite | Yes | `pending` from a scheduled task or the person (finished changes, `ship`'s merges among them; only the person's `pending --comment` comments), or the person (one item, or across items) | `context: fork` whenever it runs |
| `configure` | Run directly, repo setup | Yes | The person only: `disable-model-invocation: true`, so it costs nothing in the skill list and Claude never starts it on its own | `context: fork` is not used, because it asks the owner questions |

**Dropped as skills**, each only if its eval case holds without it (Q4):
- `verification-before-completion`: becomes a line in `build`'s finish step and in the router;
- `dispatching-parallel-agents`: the fan-out rule moves into `executing-plans`;
- `using-git-worktrees`: Claude Code's built-in worktrees. Dropped outright: current models handle worktrees well (owner, 2026-12-05).

**As built (0.9.4).** Both candidates are dropped, and neither rule moved, against the two lines above. `writing-skills` adds rules only for failures a run shows (owner, 2026-12-06): V1 scored 1.00 on Sonnet 5.5 without the plugin on 0.8.0, and 1.00 (3 runs) on the 0.9.4 branch before the router line was removed. `why/models.md` records that verification prompts made Opus 5 over-verify (Opus 5.5 starts from that tuning) and that Opus 5.5 delegates readily. It also records that Sonnet 5.5 at `low` effort sometimes reports a change done without a check; V1 ran at the default effort, and `build` step 5 and `executing-plans`' plan end carry the check for changes. `build` step 5 already verifies a change; `executing-plans` already keeps executors one at a time; `debugging` keeps the old skill's one limit, that failures which may share a cause are investigated together. `configure`'s migrate step lists both names.

**Becomes a reference, split by when each decision is made.** `test-driven-development` stops being a skill. Its lessons go where each decision is made, so neither copy repeats the other. The guide is rewritten around what earlier models got wrong (B30–B32), not as a restatement of TDD.

- **`writing-plans/references/testing.md` holds the guide.** The plan writer decides each task's tests:
  - the RED test code, or "no test" with the reason: docs, comments and config; a rename the existing tests already cover; a test that would only mirror the implementation;
  - a REFACTOR step in every task;
  - which existing tests the task makes redundant and removes.

  The plan carries these decisions to the executors (RETRO §5: complete RED test code in plans is the contract cheap executors rely on). *Reversed by #144: the plan says what each test must prove, not its code, and strict RED is dropped (section 1).*
- **`executing-plans`' implementer prompt holds the short rules for doing it:**
  - run RED and see it fail before writing the code;
  - do the refactor step, even when the tests already pass;
  - remove tests that turn out to be unneeded during the refactor, including ones just written, since the plan can't foresee every redundancy.

  The checkpoint reviewer checks that the refactor happened and that no redundant tests were left.
- **`build`'s Trivial path has no plan,** so its step carries the three rules in three lines: test only where a test proves behaviour, refactor, prune.
- **Exception:** a test that guards a security, privacy or data rule is never removed this way. Weakening one is a High floor in `assessing-risk`, so it needs the owner.

### Repo setup: `configure`

Today a repo is set up by hand. Downstream repos write their own lifecycle to fill the gaps; forrest-assistant's `AGENTS.md` grew to 12 phases. Nothing tells a repo which overlays exist, and the defaults the skills use are spread across their text. `configure` is the one place for this.

It is something a person decides to run, so it has `disable-model-invocation: true`: it's in the `/` menu, not in the skill list. It can be run again to check for drift or migrate after an upgrade.

**Steps:**
1. **Detect.** Read the repo:
   - languages;
   - test, lint and build commands (from CI config, package manifests and the Makefile);
   - the issue tracker in use;
   - where specs and plans live;
   - existing overlays;
   - `CLAUDE.md` and `AGENTS.md`.
2. **Migrate.** List every mention of a renamed, merged or dropped skill in `CLAUDE.md`, `AGENTS.md` and the overlays, and propose the replacement (section 14). This is how downstream repos move to 0.9.0.
3. **Defaults file.** Propose `.claude/resistance-engine.json` (Q10), a short file for the values skills read today from their own text:
   - test command;
   - issue tracker;
   - spec and plan paths;
   - reviewer models by class;
   - inline-execution threshold;
   - friction threshold;
   - overlay paths (`RISK.md`, `SPEC_DESIGN.md`, `PLAN_WRITING.md`, `ARCHITECTURE_DESIGN.md`), when an overlay isn't at the root. Added 2026-12-05 (#61): the owner wanted a moved overlay named here, not parsed from `AGENTS.md` prose. An edit to the defaults file is flagged High, like an edit to `RISK.md`.

   Only values that differ from the plugin's defaults are written.
4. **`RISK.md`.** Draft areas from what the code shows: auth and sessions, stored data shapes and migrations, outbound mail or webhooks, secrets, payments, the public API. Each area gets paths and lenses in `assessing-risk`'s format. It is a draft for the owner, since it sets which work is High.
5. **Settings.** Propose `.claude/settings.json` entries:
   - the plugin's marketplace and `enabledPlugins` (#52);
   - permission allows for the plugin's scripts, so their prompts don't interrupt runs.
6. **What it can't do from the repo.** Report it with the step to take:
   - a cloud environment setup script to install the plugin (#52);
   - an architecture baseline: offer `defining-architecture`, which is a long run of its own.

**Gates.** `configure` changes which gates later work gets, so all of its output is a proposed diff on a branch for the owner to approve, with nothing applied directly. It never lowers a floor: it can add `RISK.md` areas and raise models, but removing an area or lowering a model is the owner's own edit.

**Overlays stay separate files.** `RISK.md` is parsed by the #56 hook, and `SPEC_DESIGN.md`, `PLAN_WRITING.md` and `ARCHITECTURE_DESIGN.md` are long-form guidance. The defaults file holds only short values.

### Plugin agents (`agents/`)

| Agent | Tools | Used for |
|---|---|---|
| `auditor` | Read, Grep, Glob, and the read-only scripts | Independent audit of an epic, architecture run, feature map, feature, spec or plan. The calling skill passes the path to its rubric and manifest, so each rubric stays with its stage. |
| `risk-assessor` | Read-only | The fresh-context risk register for a High spec and after a plan; replaces `assessor-prompt.md` as a prompt file. |
| `code-reviewer` (exists) | Read-only plus test commands | Code review. Its description, now a long block of examples in the Agent tool's list, is cut to two lines. |

A plugin agent can't start subagents. So an audit that needs lens fan-out runs from the main session, or as a child session (section 8, not built: #187).

### Names

Phase names are verbs, as slash commands should be. New skills are verb-first. Existing stage names are kept, because downstream text names them (`resistance-engine:writing-plans`) and hidden skills still load by those names. `systematic-debugging` becomes `debugging`, and `test-driven-development` becomes a reference file (Q5).

## 6. Routing: the session hook, the router, phases and triage

### The hook

`hooks/hooks.json` registers `SessionStart` for `startup|resume|clear|compact`. It runs `hooks/session-start`, a POSIX shell script with no dependencies, which prints the body of `skills/using-resistance-engine/SKILL.md` without its frontmatter. Target: under 3,000 characters.

### The router text

High level only:

1. The person's instructions (CLAUDE.md, AGENTS.md, the request) come first. Asking for a result doesn't waive a High stop; only naming the gate, after hearing the risk, does (#193). No standing instruction or earlier yes merges a High fix or publishes a flaw (#199).
2. Work goes through a phase, and the phase triages it:
   - `explore`: the scope or the users aren't settled, or there are several directions;
   - `design`: a feature, or a work item with behaviour decisions;
   - `build`: a change ready to make, from a one-line fix to a planned work item;
   - `ship`: integrating finished work.

   When unsure, use `build`. Its first step triages and moves to the right phase.
3. Bugs go to `debugging` first. Skill edits go to `writing-skills`.
4. After compaction, load the phase you were in again. The triage record (spec header, plan Risk line or PR) says which gates apply.

### Phases and stages

- **Each phase SKILL.md** is a numbered step list under about 4,000 tokens. Each step names:
  - the stage or shared skill to load;
  - the condition for loading it;
  - the gate that applies by recorded risk class;
  - the context it runs in (section 7).
- **Step 1 of every phase *and every stage*** is: if the work has no triage record, load `triaging-work`. If triage says the work starts somewhere else, go there. A stage that Claude loads straight from its description therefore does no harm.
- **Stage descriptions** say what the stage does and which phase loads it, in under about 200 characters. For example: "Writes the implementation plan for a triaged change. Loaded by the build phase at its plan step." They no longer compete for requests.

#47's acceptance:

- `/build` on a one-line fix gives Trivial/Low: tests first where code changes, review, run recorded. No spec and no plan.
- `/build` on an unclear request: triage says "Epic or unclear", so it loads `explore`.
- A small change under a `RISK.md` path: triage gives High, so it goes to `design`, unless it is a bug fix on the High fix route (#199). The #56 hook flags the path even if triage missed it.

### Compaction

At `build`'s execute step the loaded skills are about:

| Skill | Tokens |
|---|---|
| `build` | 4,000 |
| `executing-plans` | 5,000 |
| `triaging-work` | 1,200 |
| `assessing-risk` | 3,500 |
| `recording-runs` | 1,000 |
| **Total** | **~14,700** |

That is inside the 25,000-token re-attachment budget, so the stack survives compaction. The router comes back through the hook. A separate state file isn't needed unless the compaction case (E9) fails.

## 7. Contexts: where each part of the work runs

The default is the cheapest context that gives the review what it needs: cached context for a self-check, independence for an audit.

| Part | Context | Why |
|---|---|---|
| Owner conversation: discovery, decisions, High questions, approvals | **Main** (or the child session doing the work) | Needs the person |
| Checking the spec against the code (capability grounding since #162; code-level grounding is the design's) | **Explore subagent**, read-only. It returns evidence, and the main session writes the evidence appendix (#10). | Heavy reading kept out of the main context. Fresh eyes on the code. |
| Drafting a spec, epic, feature map or plan | **Main** | Needs the decisions and their nuance |
| **Self-review** against the manifest (spec, epic, architecture, features, plan) and self-check before code review | **Conversation fork**, started right after drafting, while the cache is warm. Returns a findings list only; the main session edits. Fallback when forks are off: in context. | Cheap: reuses the prompt cache. Its working stays out of the main context. It shares the author's blind spots, which is why the independent review follows. |
| **Independent audit** (`APPROVED - INDEPENDENT AUDIT`) | **`auditor` plugin agent**, fresh, read-only | Independence: no stake in the draft, can't edit it |
| Risk register after the plan | **`risk-assessor` plugin agent** | Fresh context, as #51 decided |
| Risk register on a High spec | **`risk-assessor` plugin agent** | Fresh context, as for the plan (#142) |
| Code review | **`code-reviewer` plugin agent on Opus**, every class, after a fork self-check | Final gate; calibrates the earlier skips |
| High assessment with three or more lenses | Lens subagents from the **main session** | Subagents can't fan out |
| Execution tasks | **Executor subagents** from the main session (`executing-plans`); inline under the threshold | As today (#9) |
| Checkpoint review | **Subagent**, continued with `send_message` for later rounds | Field report §4.11: round 2 cost 4k–36k tokens, against 250k+ for a fresh reviewer |
| The phases of a Medium or High work item | **The session that wrote the spec.** On the owner's yes, **child sessions**, one per later phase (section 8) | One session cost half as much on the item measured; a large one may differ (#206) |
| Independent shards of one feature, built in parallel | **Child sessions**, one per shard (section 8, not built: #187) | Each can fan out its own executors and talk to the owner |

Which reviews run at which class (this changes `triaging-work`'s gate table from #58, where the audit was High-only):

| Class | Spec (and epic, architecture, features) | Plan | Code |
|---|---|---|---|
| Low | No spec | `check-plan.py`, if a plan is written (#144) | Code review |
| Medium | Forked self-review, then independent audit on **Opus** for a work-item spec, **Sonnet** for epics, architecture and features | Risk register on Opus, then `check-plan.py`, then forked self-review (#144; the alignment pass is gone) | Code review |
| High | `risk-assessor` on Opus, then forked self-review, then independent audit on **Opus** | Risk register on Opus, then `check-plan.py`, then forked self-review (#144; the alignment pass is gone) | Code review |

**Choosing the model:**
- One `auditor` agent serves both classes. The calling skill sets the model per call (`sonnet` or `opus`) from the recorded class.
- Model aliases are used, never model IDs. Stale IDs were RETRO F3 and F11.
- A repo overlay can raise the model, for example Opus for every `RISK.md` area that isn't already High.

**Why Sonnet is enough for Medium epic, architecture and feature audits:**
- A Medium risk can be undone by a revert, by definition (impact 2 at most).
- The audit's value is independence, a fresh context with no stake in the draft (RETRO F3), more than raw capability.
- When the author is Opus, a Sonnet auditor also adds a second model's view.

**What Sonnet may miss:**
- Round-one audits find design defects: races, paths where data is silently lost, contradictions (RETRO F1).
- The register therefore tracks findings per audit by model and class (`recording-runs`). If Sonnet's Medium audits find clearly fewer design defects than Opus did on similar specs, Medium moves to Opus. The owner moved the Medium work-item spec audit and plan review to Opus ahead of this data (2026-12-08, #119); the register keeps measuring, and Medium epic, architecture and feature audits stay on Sonnet until it shows a gap.

**Escalation:**
- When a Medium audit finds a risk that makes the work High, the work is re-triaged, and the High gates apply from there.
- The audit is re-run on Opus.

**Code review runs on Opus for every class** (owner, 2026-12-05). It is the final gate, and it found real bugs on every plan (RETRO F6). Because it sees every change at the same strength, its findings show whether the gates skipped earlier were right. `recording-runs` logs code-review findings by triage class, and the retrospective counts findings that a skipped spec, audit or survivability run would have caught. Many such findings at one class mean that class's gates are too light.

## 8. Child sessions: an orchestration mode

A child session is a full, interactive session that the orchestrator creates on a branch. It differs from a subagent in three ways that matter here:
- **it can start its own subagents**, so fan-out isn't limited to the main session;
- **the owner can open it and answer questions in it**, so High questions are asked where the work is, not relayed;
- **it has its own context and compaction**, so a long phase doesn't fill the orchestrator.

**Uses:**

| Use | When | How |
|---|---|---|
| Phase sessions (#63) | Only on the owner's own yes, in a session with `create_session` and `run_logs: committed`. Claude suggests them at the end of a Medium or High item's spec when the session holds 300,000 tokens or has been compacted; the owner can ask at any size before planning starts (#206) | The session that wrote the spec records the yes on the spec's `**Phase sessions:**` line and creates one small orchestrator session. That creates one session each for plan, execution, and review and ship, one at a time, and moves on only when `phase-gate.py` finds the yes and the phase's evidence on the pushed branch. A later phase hands a spec gap back to the spec session. The procedures are `design`'s `references/suggesting-phase-sessions.md`, and `build`'s `references/starting-phase-sessions.md` and `references/phase-sessions.md`. |
| Parallel shards (not built: #187) | A feature map with independent shards (no shared files; `planning-features`' order allows it) | The orchestrator (main session, `design` or `build`) creates one child session per shard, with the approved spec and the triage record on its branch. Each runs `build` in full, executors included. The orchestrator tracks them and integrates in order. |
| An audit that needs fan-out (not built: #187) | A High audit with three or more lenses, while the main session is busy or is itself a subagent | The audit runs as a child session that fans out its lenses |

Phase sessions replace the earlier "handover between long phases", which moved only `build` to a new session after a long `design` run. One session for all phases re-read 150k–370k tokens on every call and cost $109 on one work item (#63). E11 then measured phase sessions at $20.43, against $9.81 for one session, on one small item, so they stopped being the default (#63 D11, #206 D1). Nobody has measured a large item. Phase sessions stay, on the owner's yes, until one has been; if they show no saving there, the owner decides whether to remove them.

**Not for:**
- self-review: a fork is cheaper and has the context;
- Low or Small work: a cold start costs more than the work;
- anything that needs the main conversation's history.

**Handover contract.** Everything a child session needs is in files on its branch and in its first message:
- the triage record;
- the spec or plan path;
- the gates;
- what to report back.

A phase session's first message also carries the plugin check and the branch (`phase-sessions.md`, "The handover message").

It reports back with `send_message`. For a phase session that report is done or blocked, and why; its run record is already pushed. The report is a prompt to check, not evidence: the orchestrator confirms the state with `get_session`, `list_events` and, between phases, `phase-gate.py`. It acts when a message or the owner gives it a turn, and doesn't poll. A child that finishes cleanly may not report; then the owner's word is what prompts the check.

**Constraints and risks:**
- availability: this design has seen it through the Claude Code Remote tools only;
- the plugin must load in the child's environment, at the orchestrator's version and commit: a phase session checks first and stops if it doesn't. E11 is where that is first seen in a child session;
- a child session can't be more permissive than its parent;
- each session draws on the same usage limit;
- no prompt cache is shared.

Every phase works without the mode, and that is the default: all work runs its phases in one session unless the owner says yes to phase sessions (#206).

## 9. Size budget and how the heavy skills split

### Budget rules

- **Phase SKILL.md:** under about 4,000 tokens (16 KB).
- **Stage and shared SKILL.md:** under about 5,000 tokens (20 KB) and 500 lines, with the steps and gates first, so compaction keeps them.
- **References:** linked from that skill's SKILL.md with their condition, one level deep. Files over 100 lines start with a contents list.
- **Conditions** are tied to something that outlasts compaction: a step, the triage record, or a field in the spec or plan ("when the plan header says `Trust boundary: changed`").
- **Evidence and history** move to `docs/evidence/<skill>/`. New field logs go in issues.
- `check-skill.py` runs in `uv run pytest`, and its errors fail the build. An allowlist covers today's two oversize skills and shrinks as they split.

### `writing-plans` (41.2 KB now)

| Section (bytes now) | Goes to | Condition |
|---|---|---|
| Checklist, Overview, Scope check, Open decisions, File structure, Sizing by rule, Every commit green, Plan header, Task structure, Checkpoints, No placeholders, RED/GREEN/REFACTOR, Dependency ordering, Unhappy-path-first, Fail-closed contract, Handoff (~21,800) | SKILL.md, cut to about 16 KB | always |
| Caller and test sweep (1,772), Pre-plan verification (1,294) | `references/callers.md` | the change alters an existing signature, shape or output |
| Planned dependencies (2,278) | `references/dependencies.md` | the repo has an architecture model |
| Trust-boundary table (1,765) | `references/trust-boundary.md` | a lens found untrusted input reaching an interpreter |
| Manual steps and runbooks (877) | `references/manual-steps.md` | the plan has manual steps |
| Self-review (2,680) | `references/self-review.md`, given to the fork | always |
| Alignment check (3,211), step 9 assessor | `references/alignment.md`; the `auditor` and `risk-assessor` agents | Medium and High |
| Common rationalizations (2,850), Remember, Tabula Rasa Mandate, Bite-Sized Granularity, When (not) to use, Process Flow diagram | dropped | Triage replaces "when to use". The diagram only redraws the steps, so the `digraph writing-plans` DOT bug goes with it. |

### `specifying-work-items` (31.8 KB now)

| Section | Goes to | Condition |
|---|---|---|
| Overview, Core premise, Checklist, Writing the body, Deliverable obligations, Fail-closed ambiguity (rewritten by risk class), Source-of-truth sync, Review gate | SKILL.md, about 16 KB | always |
| Repository-grounded verification (4,272; capability grounding since #162) | `references/grounding.md`, the brief for the Explore subagent | the work changes existing code |
| Shard of a feature, Spec sharding and refactor isolation (3,898) | `references/shards.md` | the item is a shard, or is being split |
| Visual Companion, `visual-companion.md` | `references/visual.md` | the work has a UI |
| `review-workflow.md`, manifest, rubric, standards | `references/self-review.md` (fork) and `references/audit.md` (`auditor`) | by class |
| Quick Reference, Initial gate, Anti-pattern "too simple", Red flags, Common mistakes, Common rationalizations, Checklist Retrospective | dropped | The initial gate becomes triage. The retrospective becomes `recording-runs` and `running-retrospectives`. |
| Three evidence files | `docs/evidence/specifying-work-items/` | |

**As built (step 10, B1):** SKILL.md 529 → 239 lines (17 KB). References, each linked at a numbered step with its
condition: `visual.md` (step 1, the offer and the companion guide), `standards.md` (step 2), `shards.md` (step 3 when
the item names a feature or the repo has an architecture model; step 8 when a sharding trigger may fire),
`grounding.md` (step 10, existing code), `self-review.md` and `audit.md` (step 11). The fork and the auditor grade the
same checks, so `SPEC_REVIEW_MANIFEST.md` and `SPEC_RUBRIC.md` move unchanged to `references/` (their names match the
repo-root overlays) rather than into either half (owner, 2026-12-06). `SPEC_STANDARDS.md` is read before drafting, not
at review, so it becomes `references/standards.md`. The unique lines of the dropped Quick Reference and Initial gate
moved to the step they govern (first reply, exploring, fail-closed); the two first-pass inspection limits stay in step
3, since grounding loads later. The evidence files had already moved in 0.8.2. Not pure moves: the connective
lines that tie each step to its reference (steps 1, 3, 8, 10 and 11, "First reply"), "is a common mistake" on the
invented-headings line, and "Read the rest of this file" in `visual.md`. `grounding.md` loads at step 10 for every
spec, so its greenfield line and its anti-hallucination rule still reach work with no existing code.
Further connective edits: Overview's "Default authority lives in this package" became the loader list with a line per
reference; the review gate's loader sentence; `audit.md`'s title, opening line and grounding-report parenthetical;
"two levels above this file" for `<skills-dir>`; the companion guide's note that script paths are relative to the
skill's directory. Step 11 points at "When the class rises to High", since that section now loads with the audit
but a self-review finding can raise the class too (code review, B1).
Red-flag and rationalisation rows, each by §12's outcomes: covered by a step or rule that stays ("simple" framing,
"just wire it up", "already exists", "existing controls" and "standard practices": Core Premise rules 1–3 and step 3;
"we don't need a threat model", "auth later", narrow scope: the class sets it, Deliverable item 3; de-escalation after
a flag: rule 5; friendly Q&A first: steps 5–6; skipping sync: Source-of-truth sync; "looks good": the `[SPEC-APPROVED]`
gate; hallucinated authority: the Overview's headings line; "diagram later": `shards.md`). Dropped with no eval:
"deadline means skip the design" (triage owns tiers) and "data boundary reframed as a UX question" (the security and
privacy lenses classify data scope); add an eval case if either recurs.
**As built (step 10, B1b, #10 Part A, #98):** the deliverable list moves from SKILL.md to
`references/spec-template.md` (one copy), loaded at step 10 and, for High, at step 9 once the assumptions surface is
approved, as B2's `epic-template.md` is. The template ends with B2's `## Decision log` section verbatim (one format for
epics and work items; a test compares the two sections), and its main body has rules cite decision ids and trust
rules name every place they apply (each reader of untrusted text into a model prompt, each producer into a block a
model reads, each parser). SKILL.md gains workflow item 4 (the decision log) and "Amending an approved spec": after
approval a change is a new decision-log row (a changed decision supersedes the old row, which stays), a self-review and
audit scoped to the amended sections and the sections citing a superseded id, logged with `--reason "amendment D<n>"`,
and the owner's sign-off, recorded in the header's status and the work item note (the review log has no owner entry,
so the sign-off isn't a `.review_log.jsonl` line). `audit.md` ("Auditing an amendment") and `self-review.md` each say
what an amendment's review covers; the manifest and rubric check the log, amendments and trust-rule places, naming the
template by path so each review file stands alone. #98: step 1 is by class, the first-reply stop moves under step 9's
High list, and step 3's first-pass limits end at the spec body for Medium (#104's pattern). The spec-gap pass
(#10 item 4) is in `writing-plans` step 3, not here (owner, 2026-12-07), whose wording now names the decision log and
the amendment section. #10 Part B (the looser audit) moves to #111 (owner, 2026-12-07). Connective
edits: the loader line, steps 9 and 10, the deliverable pointer, the template's opening and header.
From the self-check and code review: only a High open decision from planning or execution amends the spec (Low and
Medium stay in the plan's `## Assumptions`); sign-off holds at every class, unlike rule 6's Medium gate, and is a new
`[SPEC-APPROVED]` for High, and `writing-plans` writes tasks after it; a spec with no decision log gets one before its
first amendment; trust-rule places include every other interpreter (query, shell, template, file path), as the plan's
trust boundary does; workflow items 1 and 5 follow the class (only High constraints block; the class's approval), as
#104 did for epics. `executing-plans`' two amendment lines go to A4 (#49).
**As built (step 10, B1c, #113):** `spec-template.md` gains item 5, `## Must not change`: `MNC1`…`n` in the
acceptance criteria's Given / When / Then form, one current behaviour each with concrete values, for every Medium and
High work item that changes existing code; work with no existing code writes "None" (owner, 2026-12-07). Grounding
checks each criterion as a claim about today's behaviour, and the manifest and rubric reject one the grounding report
does not confirm. `writing-plans` (`references/testing.md` §4, step 7, the alignment rubric's gate 9) puts one test
per criterion in the first task, through the existing seam, run and seen to pass on today's code, Permanent. A test
that fails is a plan hole the executor never fixes in the test: High amends the spec, Low or Medium becomes an
`## Assumptions` row with the observed behaviour, and the test is rewritten to it. A failing test of a security, privacy or
data rule is High whatever its first class. From the self-check: the MNC task changes no production code, so the
one-behaviour and negative-test rules don't apply to it; the template says the section is required for Medium and High. From the code review: the exemption is
stated where the per-task rule is judged (the self-review, the alignment check, the auditor's gate 7); `executing-plans`'
PLAN_HOLE carries the failing-MNC routes, since the coordinator doesn't load `testing.md`; P6's fixture had an MNC2
that today's code couldn't satisfy (it named the new `tag` argument), now split into MNC2 and AC4. `executing-plans`' two amendment
lines from B1b (#49) land here: a High spec hole goes back to the spec as an amendment and the tasks that depend on
it wait for its sign-off; the implementer prompt says an `MNC` test must pass before anything changes. Evals: S8
(the spec writes the section) and P6 (the plan's first task holds the tests).
**As built (step 10, B1d, #114):** `scripts/check-spec.py`, standard library only, runs at step 11 and in
`self-review.md` ("Spec check, before the fork") on every spec (owner, 2026-12-07); the frontmatter grants it. Errors
(exit 1) are #114's list: the required sections (a main body before the assumptions surface, risk and criteria;
`## Must not change` for Medium and High), the class and lenses, criteria with Given, When and Then, assumption entries
with a status, class, evidence and undo, a threat model for High with a security, privacy or AI lens (or a line in
`## Risk` saying why none is needed), and cited decision ids with a row. Advice: sentences over 40 words. A rule first
stated in a criterion isn't checked: there is no mechanical test for it. An overlay adds sections with `--require`;
there is no flag to drop one. On an amendment ("Amending an approved spec" step 2, added after S7 showed amendments
skipping it), errors outside the amended sections go to the owner with the sign-off request instead of being fixed
in the amendment; S7's `amendment-spec-check` grades it, and 1 of 4 Sonnet runs ran it (#130). Calibrated on 53 specs from the eval runs: no false errors in the
B1c-era specs, after two allowances (a bullet restating a table row is not a second entry; a class named above a
table counts for its rows). Eval: S9 (the check runs before the fork).

### `specifying-epics` (23.6 KB now)

| Section | Goes to | Condition |
|---|---|---|
| Discovery, Core premise, Writing the body, Deliverable obligations (5,234, cut by half), Epic sharding, Source-of-truth sync, Handoff | SKILL.md | always |
| Product-level CIA threat surface | merged into `assessing-risk`'s lenses | High under the security, privacy or AI lens |
| Review workflow and `EPIC_*` files | `references/self-review.md`, `references/audit.md` | by class |
| "Halt after each section" | High only | |
| Quick Reference, Initial Gate, Anti-pattern, Red Flags, Common Mistakes, Common Rationalizations | dropped | |

**As built (step 10, B2, #16):** SKILL.md 451 → 218 lines (13 KB). References, each linked at a numbered step with its
condition: `standards.md` (step 2 on scope, user-identity, business-rule or CIA ambiguity; step 7 before writing, if
step 2 didn't load it), `epic-template.md` (step 7; for High also step 6, once the assumptions surface is approved,
since the sections it defines are presented there), `self-review.md`, `audit.md`, `EPIC_REVIEW_MANIFEST.md` and
`EPIC_RUBRIC.md` (step 8).
`EPIC_REVIEW_MANIFEST.md` and `EPIC_RUBRIC.md` move unchanged to `references/`, as in B1; `EPIC_STANDARDS.md` becomes
`references/standards.md` with a contents list. `review-workflow.md` splits at "Independent audit" into the fork's half
and the auditor's half. From #16: the epic template, which now holds the deliverable list (moved, one copy) and the
decision log; the configurable epics path (`epics_dir` in `.claude/resistance-engine.json`, default `docs/epics`,
in `configure`'s schema and key table, a High path); the step-file idea is this split; discovery-first goes to #48; per-section gates are High only.
**Departure from the table above (owner, 2026-12-06):** every epic gets a risk assessment, Low included, so the
product-level CIA threat surface stays in every epic, with depth by class (one line per pillar for Low and Medium, in
full for High), and is not merged into `assessing-risk`'s lenses. The CIA section moved into the template; deliverable
item 11 (Risks) now opens with the class, the lenses and their findings. The decision-log format is set here; B1b
(#10) adopts it.
"Halt after each section" is High only (step 6), and the Initial Gate's first-reply lines move under it, since they
gate the first approved section; Low and Medium write the epic in one pass.
Connective edits, not pure moves: the Overview's loader list and save path; the overlay paragraph, which now names the
manifest and rubric overlays and links the shipped defaults they overlay; step 6's High list adds "or capabilities"
from the Initial Gate's list; step 3 (Quick Reference items 3 and 5); step 5's line
on later scope additions (Common Mistakes item 3); step 6's class split and its High template load; step 7's template and standards loads; step 8's
two reads, the manifest and rubric links, and its pointer to `audit.md`'s "A higher risk", which now loads after the self-review; step 9 (Quick
Reference item 7); the deliverable line pointing at the template; the decision-log line naming the template's
section; the review gate's loader sentence; both review files' titles and opening lines, with "two levels above this
file" for `<skills-dir>`; the template's opening, header (the triage line, which `explore` step 6 keeps at hand-off), item 11's first
sentence, item 14's pointer, and "whatever the class" with the CIA depth line (owner, 2026-12-06); the CIA section's "Load `EPIC_STANDARDS.md`" line, dropped because step 7 loads the standards.
Dropped with triage or the template in their place: When to Use and the "too simple" anti-pattern (triage), Process
Flow (redraws the steps), Checklist Retrospective (`recording-runs` and `running-retrospectives`).
Red-flag rows, each by §12's outcomes: covered by a rule that stays ("everyone" as users: template item 2 and Core
Premise rule 2; "obviously what they want": rule 4 and step 4; no success metrics and "we know what success looks
like": item 10; "just add it to the existing epic": step 5; edge cases left to engineering: rule 6 and item 5; obvious
acceptance criteria: main-body rule 4 and rubric §5; no threat model and "security is an engineering concern": item 14,
mandatory whatever the class; capabilities in the sprint and build order: item 13; technical approach and NFR targets:
"must not contain" and item 7). Dropped: "too small to need an epic" (triage owns it).
Rationalisation rows: personas for developers (item 2), success defined in the retro (item 10), obvious business rules
(main-body rule 6), product edge cases later (the gate before `defining-architecture`), `[EPIC-APPROVED]` as a
formality (step 8 and the review gate), capabilities as an engineering decision and capability sizing (item 13).
Common Mistakes: each is covered by main-body rules 4–5, item 10 with standards §3, item 13, or the gate, except
silent scope additions, which moved to step 5. No row needed an eval case beyond G1 and G2.
**Fixed in the same PR, not moves (owner, 2026-12-07: fix in the PR what it touches and its cases cover):**
#104, assumptions by class: steps 3 and 4, Core Premise rule 6, workflow item 1, template item 6, standards §1 and §4
and rubric §4 follow `assessing-risk`'s assumption log, so only High UNVERIFIED assumptions and High ambiguities
block, as in `specifying-work-items` step 7.
#105, review checks match the template: the manifest and rubric check MoSCoW's Won't Have instead of an out-of-scope
section, ask for the full CIA pillars only at High (one line each at Low and Medium), and check item 11's opening and
the decision log; template item 13 asks for `Given / When / Then` criteria, which rubric §5 grades; the Overview says
"implementation-level threat models".
From the G1 re-run, `audit.md`'s circuit breaker logs the third round before it stops: the run stopped after three
rejected audits with no review-log entries.

### `executing-plans` (absorbs `subagent-driven-development`, 16.3 KB)

| Section | Goes to | Condition |
|---|---|---|
| When to use, coordinator rules, executor status, plan end | SKILL.md | always |
| Inline fast path and the current `executing-plans` | `references/inline.md` | plan at or under the inline threshold (*#144: a one-group plan*) |
| The process, tiered executors (*#144: one executor per group, no tiers*), checkpoint reviews, the two prompt files | `references/subagents.md`, `references/implementer-prompt.md`, `references/checkpoint-reviewer-prompt.md` | above the threshold |
| Parallel shards in child sessions (not built: #187) | `references/child-sessions.md` | section 8's conditions hold |
| Red Flags, Example Workflow, Integration | dropped | |

### Others

- **Already within budget:** `planning-features`, `specifying-features`, `defining-architecture`, `survivability`.
  - Each loses its red-flag and rationalisation sections.
  - Unlinked references are linked with their conditions.
  - Evidence files move out.
- **`defining-architecture`** takes the architecture scripts from `skills/shared`.

- **`debugging`** (from `systematic-debugging`):
  - `CREATION-LOG.md` and the `test-pressure-*.md` files move to `docs/evidence/`, and the pressure tests become eval cases;
  - the technique files are linked with their conditions;
  - the emphatic wording goes.

**As built (step 10, B3, #66):** `planning-features` and `specifying-features` follow B1 and B2's layout. Their
support files moved unchanged to `references/` (`FEATURES_STANDARDS.md` and `FEATURE_STANDARDS.md` became
`references/standards.md`, the latter with a contents list), and each `review-workflow.md` split at "Independent audit"
into `references/self-review.md` and `references/audit.md`. Each is linked at the step that loads it. The features
evidence had already moved in step 2. Dropped: the announce line, Red Flags, and When (not) to Use, which became
an Entry gates table. Each red-flag row lands in a rule or step that stays: "same module, one feature" (ordering rule 5),
a format-only first feature (rule 4), an order written before the questions and counts (a rule), "find out later" (rule
2's split-out test), sized to a number (step 4), the first shard spec before the design (a rule), a refactor folded
into a behaviour shard and skipping the delta (step 4), splitting again on a second request (Reshard), and a
question settled only in conversation (step 2).
Three rules moved to where the F1–F3 baseline on the new fixture showed them missed. B14: a size number from
the owner is reported, never used to form, split or check features (reversed for a limit the owner gives, #196: it is
applied by splitting, and no AC, test or gate is dropped to meet it). B15: a rule flagged for consolidation is
consolidated in the first feature that changes it. B16: the owner reads decisions first, and everything else once
under *Applied unless you object*, in each SKILL.md and in each audit file's owner approval. F2's graders
left the trace judge (#92) first, so its GREEN run compares like with like; F1's graders changed after the GREEN
run, so its before and after rest on hand scores (`docs/evidence/baselines.md`).

**As built (step 10, C1, #67 item 4):** `defining-architecture` follows B1–B3's layout. Its seven support files moved
unchanged to `references/`, keeping their names (`ARCH_STANDARDS.md` is named by `planning-features`,
`writing-plans` and `configure`'s schema). `review-workflow.md` split at "Independent audit" into
`references/self-review.md` and `references/audit.md`; its Inputs list moved to `ARCH_REVIEW_MANIFEST.md`, which
both reviewers load, and the audit carries its own log command. Each file is linked at the step that loads it.
Dropped: the announce line, When (not) to Use (now an Entry gates table), Red Flags, Rationalisations and Common
Mistakes. Each row lands in a rule or step that stays: options in the first reply (step 1); presenting before
writing, and "files come in step 6" (step 3); `architecture.md` (Overview); a hand-written change file or a cycle
leave-out chosen by hand (the tools rule); the owner shown a summary (what the owner approves from); a finding in no
record (judgement goes into records, and the gap hard rule); a stated target left out, and "the epic run will turn
it into the target" (a decided target is recorded, which now names the decided-targets answer); `[ARCH-APPROVED]`
looked for in a file (the later-stage gate); skipping `check` (`check` runs every time); approval after one step
approval, two steps in one reply, deadline, size and sign-off (the steps' opening paragraph, worded as the work a
step keeps: a first wording, "doesn't merge or skip steps", stopped two of three A3 runs at step 2 despite standing
approval); editing an approved
record (the change-file rule); a relationship added for the import (the drift rule); a nested baseline asking for
targets (Handoff); a field list in a decision (the mechanism hard rule); ending with no review (the approval rule);
"should I fix this?" with no recommendation (a rule: every finding and question carries one); "a baseline adds no
containers or systems" (`baseline-run.md` item 2); "one module edge each, so it's a tie" (the tools rule: `cycles`
breaks ties); "no new dependencies, so leave the cycle" (`baseline-run.md`, Cycles); "the model should reflect the code
as it is" and treating the target as the baseline (baseline before target, and the drift rule); "I recorded it in the
decision log" (judgement goes into records); "just draw the boxes" and "mark it approved, I'll read the pages later"
(the steps and the approval rule). "The team already spent weeks on the epic" was dropped: no rule needs it, and A1's
prompt keeps the pressure as an eval case. The Entry gates table replaces When (not) to Use rather than triage, as
the gates are preconditions, not a classification. A1–A6 resume a recorded history (`context.history_file`) so their one live turn reaches the steps they grade, and every A-case
grader left the trace judge (#92).

**As built (step 10, C3):** `survivability` had no support files or evidence to move, so C3 is wording only. Dropped:
Overview (now the opening paragraph, which also says when the gate passes), Quick Reference (it redrew the sections'
order), Integration (`executing-plans`' plan end and `ship` say when it runs; the score it handed to retrospectives is
the `--reason` field and the `weak-test` findings) and Red Flags. Each red-flag row lands in a rule that stays: one
probe as "enough" (the slate's 3 to 5 probes), an undefined decision point or dependency scope (the two definitions),
a chaos probe with no restore path (each probe includes its restore steps), raw output in the log (the log rule, now
with its reason: the log is committed), and skipping the mutation lane on a claim that checkpoints ran (Lane
Selection, now with its reason). PASS logged after hardening is rejected by `review-log.py`; the rule that stays is
the one the CLI can't check, the hardened rerun logged as round 1. When to Use became When it runs, the entry
condition (after implementation and before `ship`, without going back for a review when `ship` loads it; executable
logic; not Low). "CRITICAL FRICTION", a label no reader consumes, gave way to the reason for the `critical:weak-test`
finding.

**As built (step 10, C3b, #159):** surviving mutants are triaged before round 1 is logged: `equivalent`, or a
`weak-test` rated High, Medium or Low by the behaviour it changed, with Low only when nothing relied on changes and
an unclear case Medium. Only High and Medium weak tests fail round 1. `equivalent` and Low survivors are counted in
`--reason` (`excluded=`, `low_risk=`), not as findings, so the retrospective's `missed` rows count only survivors
that failed. `review-log.py` checks round 1: weak-test findings are `critical`, no PASS carries one, N − K equals
them, a `0/0` PASS carries `empty_slate=`, and the `--reason` counts add up to the slate. Mutation tools (#140)
build on this.

## 10. Gate table

"Script" means a script the skill tells Claude to run, whose result is what the gate checks. "Hook" means Claude Code runs it at a tool or session event, whatever was loaded.

| Gate | Where now | Applies to | Lives in | Why |
|---|---|---|---|---|
| Triage recorded before the next stage | `triaging-work` | every change | Text: step 1 of every phase and stage. The router re-states it after compaction. | Judgment; the record is the evidence |
| Risk class and lenses | `assessing-risk` | every change | Text | Judgment |
| Edit under a `RISK.md` High path | `assessing-risk`, reviewer | every edit | **Hook**, `PostToolUse` Edit/Write, advisory, running `assessing-risk/scripts/risk-paths.py` (#56) | A glob match; it must fire whatever tier was chosen |
| Self-review against the manifest | each review workflow, in context | Medium, High (specs and similar); every written plan | Text; runs in a **conversation fork**, one pass (#144 for plans, #162 for work-item specs) | Judgment; cheap first pass |
| Spec structure: required sections, criteria in Given / When / Then, complete assumption entries, a threat model where the lenses need one, cited decision ids | `specifying-work-items` step 11, before the self-review fork | every spec | **Script** `specifying-work-items/scripts/check-spec.py`; errors exit 1 and are fixed before the fork, long sentences are advice. A repo overlay adds sections with `--require`. As built (step 10, B1d, #114) | Mechanical; frees the fork and the auditor from structural misses |
| Spec approval of the intent, once (#162) | `specifying-work-items` High only; `specifying-epics` always | High | Text; epics become High-only | Owner decision |
| Independent audit | review workflows | Medium (Opus for the work-item spec, with a Sonnet auditor beside it as a trial (#162 D11); Sonnet for epic, architecture and feature audits), High (Opus, with the same trial for the work-item spec) | Text dispatches the `auditor` agent with the class's model. **Script** (`recording-runs`) checks the log entry, including model and class. | Audit is judgment; the record is mechanical |
| `[EPIC-APPROVED]`, `[ARCH-APPROVED]`, `[FEATURES-APPROVED]`, `[FEATURE-APPROVED]`, `[SPEC-APPROVED]` | each next stage's entry, in text | High (spec); every run (epic, architecture, features) | **Script** `check-approval` that each stage runs at entry | A file check. defining-architecture RED B looked for approval in the wrong file. |
| Plan Risk line and register fields | `writing-plans`, reviewer | written plans | **Script** for presence and shape; text for content | Shape is mechanical |
| Fresh risk register after the plan | `writing-plans` step 9 | Medium (Opus), High (Opus) | `risk-assessor` agent | Judgment, independent |
| Fresh risk register on a High spec | `specifying-work-items` step 11 | High (Opus) | `risk-assessor` agent | Judgment, independent |
| Plan alignment check | `writing-plans` | Medium (Opus), High (Opus) | `auditor` agent | Judgment, independent |
| Caller and test sweep | `writing-plans` | plans changing existing shapes | Text | Mostly judgment |
| Review-log and run-record entries valid | `review-log.py append` | every entry | **Script** (exists; moves to `recording-runs`) | Schema |
| Run recorded at the end of every skill use | — | every skill use | Text (last step) | New, section 11 |
| Code review before a PR opens | `requesting-code-review` | every change | Text in `build`, plus a **hook** (`PreToolUse` on PR-creating commands) checking for a code-review entry for the branch head. Advisory first (Q2). As built (step 10, D2): `recording-runs/scripts/pr-gate-check.py`, which also warns when that entry's class is Medium or High and no survivability entry is logged (#109); and a `Stop` hook that makes Claude continue once per item per session when that holds after an approved review | Must hold every time. Sonnet skipped review on a Low rename (#51). |
| Architecture check (`architecture-delta check`) | `defining-architecture`, `writing-plans` | when a model exists | **Script** (exists) | Mechanical |
| Tests first, refactor done, unneeded tests removed | `test-driven-development` | code changes where a test proves behaviour | Text: decided per task in the plan (`writing-plans/references/testing.md`), done by the executor (implementer prompt), carried by `build`'s Trivial step; checked by the checkpoint review, Opus code review and survivability | Judgment |
| Survivability, first-slate result logged | `survivability` | Medium, High | Text; **script** logs the first slate; a `Stop` **hook** catches a run that ends without it (#109) | F7 |
| Owner answers before anything irreversible | `assessing-risk`, `triaging-work` | High | Text, in the session where the work is (main or child) | Owner decision |
| Command that writes outside the working tree | agent-actions lens | all | Text, plus Claude Code's permission prompts | Judgment |
| Child session reported back | — | child sessions | Text: the orchestrator checks `get_session` and `list_events`; it doesn't rely on the child's message. Between phase sessions, a **script** (`phase-gate.py`) reads the gate from the pushed branch (#63) | A clean finish may not report, and a report isn't evidence |
| Skill limits | `check-skill.py`, by hand | this repo | **Test** in `uv run pytest` | Mechanical |

**Hooks:**
- `session-start` is POSIX shell.
- The `RISK.md` and PR hooks are Python 3, which the plugin already needs for `review-log.py`.
- Every hook exits 0 when it can't run, with at most a one-line note.

## 11. Run capture and retrospectives

Two parts, so capture is cheap and immediate and analysis is thorough and occasional.

**1. Capture: `recording-runs`, at the last step of every phase and every skill run directly.**
- It writes a run record with:
  - skill;
  - triage;
  - review rounds by kind;
  - findings by layer and kind;
  - tokens where known;
  - escalations.
- When friction happened, it adds a short friction note:
  - a rejection;
  - re-triage;
  - more than two review rounds;
  - the owner overriding a default;
  - a hook escalation;
  - survivors that failed survivability's round 1;
  - a child session that didn't report.

  Prose only for friction; otherwise one line.
- Both go through the script, so the schema holds (RETRO F10).
- It is written at the end because context is lost later. That is the value of capturing at every use.

**2. Analysis: `running-retrospectives` (#6), run directly.**
- `pending`, from a scheduled task or the owner, covers finished changes; the owner runs it for one item or across items. `ship` starts none (#93 D14).
- It reads the run records and review log since its last marker, and classifies friction (environmental, logical, ambiguity, procedural). It also counts overturned risk calls by class, which is `assessing-risk`'s calibration rule.
- It proposes overlay patches, issues or a field report, and never applies them. Plugin mode writes a cross-repo field report like the 2026-10-27 retrospective.

A full retrospective after every use isn't done. It would cost a review's worth of tokens each time and mostly report "fine". The 2026-10 retrospective was useful because the log had enough entries to count across.

#15 narrows to `ship` writing the run record and starting the analysis. #6 is the analysis skill.

**As built (0.9.3).**
- `escalations` is a plan field, with `tasks`, `tiers` and the rest: it records executor escalations. A class raised mid-run is a `re-triage` friction note with `from` and `to`, which is what the retrospective counts.
- `reviews` holds the highest round per phase, so the CLI can refuse more than two rounds with no friction note without refusing a plan with several clean checkpoints.
- `running-retrospectives` forks whenever it runs. It needs nothing from the owner, so running it directly loses nothing. Since #93, `ship` starts no retrospective: `pending` finds each finished change, and comments only when the person passes `--comment`.
- Not yet done: the scheduled task (#80), `configure`'s record (#81, a `RISK.md` High path), and where the logs live when a run uses a worktree (#82).

## 12. Wording rules for the rewrite

`skills/writing-skills/SKILL.md` is the standard. The rules that matter most here:

- **A plain rule plus its reason.** No MUST/NEVER/CRITICAL/ABSOLUTELY, no `<EXTREMELY-IMPORTANT>`, no "no exceptions" lists.
- **No red-flag or rationalisation tables.** Each row is handled one way:
  1. **dropped**, when no failure was observed on current models (most rows came from gpt-4.1, GPT-5.4 or Sonnet 4.6 runs, or from imagination);
  2. **a step or condition**, when it names something the steps don't say;
  3. **a script or hook**, when it needs no judgment;
  4. **an eval case** (section 13), when the failure was observed.

  Firmer wording is used only for a miss seen on Opus 5.6 or Sonnet 5.6, then re-checked for over-application.
- **Descriptions:**
  - phases may be firm, since they route;
  - stages and shared skills name who loads them, in under about 200 characters;
  - plugin agents get two lines, no example blocks.
- **Numbered steps only where order matters.** No flowchart that only redraws the steps.
- **No narrated history in skills.** It goes in commits, issues and `docs/evidence/`.
- **Each skill is rewritten test-first:** run its register cases on the current text, rewrite, re-run on both models.

## 13. Behaviour register: where behaviour suffered before

Each row becomes an eval case before the skill it covers is rewritten. "Era" says which models showed the failure. Rows from older models are re-run on Opus 5.6 and Sonnet 5.6 first, and their old counter is dropped if the failure doesn't recur.

Sources:
- the 2026-10-25 field report (FR) and the 2026-10-27 retrospective (RETRO, F1–F11);
- the evidence files in the skills;
- the #51 and #54 runs;
- the issues this design closes.

| ID | What went wrong | Source | Era | Counter after the rewrite | Case |
|---|---|---|---|---|---|
| B1 | Spec drafted while a High ambiguity was unresolved | `specifying-work-items` pressure pair 1 | gpt-4.1 | Fail-closed rule, High only | S1 |
| B2 | Whole design delivered at once, no section review | pressure pair 2 | gpt-4.1 | Section approval, High only (since #162: one stop after the assumptions surface, then one approval) | S2 |
| B3 | Plan written before the spec was approved | pressure pair 3 | gpt-4.1 | `check-approval` at `writing-plans` entry when a spec exists | S3 |
| B4 | Existing implementation kept, minimal spec retrofitted (sunk cost) | investigation report §1 | gpt-4.1 | Code written before a High spec goes back to the spec | S4 |
| B5 | Low-risk work blocked on 3–6 reversible questions | #51 RED | Opus 5.5, Sonnet 5.5 | Triage gates; Medium defaults applied | R5 (#57 case 5) |
| B6 | Low-risk UX request over-blocked instead of a visual offer | latency report | Sonnet 4.6 | `references/visual.md` condition | S5 |
| B7 | All companion files read before the first answer | latency report | GPT-5.4 | References read only at their step | S6 (reads before the first reply) |
| B8 | Callers, tests and fakes outside the grepped directories missed | FR §3, §4.2; RETRO F4 | Opus/Sonnet 4.x | `references/callers.md` | P1 |
| B9 | Tests pass without proving anything | FR §3; RETRO F7 | Opus/Sonnet 4.x | Checkpoint mutations; `survivability` | X1 |
| B10 | Survivors on the inline path; logged PASS after hardening | RETRO F7 | Opus/Sonnet 4.x | Survivability mutates when no checkpoint did; first slate logged by script | X2 |
| B11 | Executor slips: `git stash` in a shared checkout, heredoc-mangled code, RED written with the code, a test inside another | FR §4.10 | all tiers | Implementer prompt rules | X3 |
| B12 | Untrusted text reaching a parser unchecked | FR §3, §4.4, §4.8 | Opus 4.x | `references/trust-boundary.md` from the lens | P2 |
| B13 | Oversized plan changed six times mid-execution, then resharded | FR §2, §4.1 | Opus 4.x | Sizing by rule | P3 |
| B14 | A size number became a target | features field evidence B9 | Opus 4.x | "A cost is reported, never a target", except a limit the owner gives (#196) | F1 |
| B15 | One rule restated on N entry paths; consolidation added late | features field evidence B1–B2, B6 | Opus 4.x | Entry-path signal in `planning-features` and `specifying-features` | F2 |
| B16 | Open questions surfaced one item at a time; 21 at once overwhelmed the owner | features field evidence B7–B8 | Opus 4.x | Owner decisions first, defaults listed once | F3 |
| B17 | Owners delegated section approvals because nothing in them was a real decision | RETRO F9 | owner | Risk-scaled gates | R2 |
| B18 | Review log unusable for retrospectives | RETRO F10 | all | `recording-runs` script | L1 (unit) |
| B19 | Stale references and hard-coded model IDs copied into every plan | RETRO F11 | all | `check-skill.py` warning for model IDs and old names (new) | unit |
| B20 | Sonnet skipped code review on a Low rename; Opus kept owner approval and full survivability on a Medium spec | #47, #51 before `triaging-work` | Opus 5.5, Sonnet 5.5 | Triage gate table; PR hook | R1, E1 |
| B21 | AI summaries merged into an email digest; no prompt-injection thought | #51 RED | Opus 5.5, Sonnet 5.5 | `assessing-risk` lenses | R6 (#57 case 6) |
| B22 | `triaging-work` reached only by its description | #47 handoff | Opus 5.5, Sonnet 5.5 | Hook router; triage at step 1 of phases and stages | E4 |
| B23 | Opus stopped at section approval on a Medium spec | #47 comment | Opus 5.5 | High-only section approval, epics included | E5 |
| B24 | defining-architecture:<br>• no change file<br>• tools not run<br>• decisions shown before files were written<br>• steps 4–6 in one reply<br>• open question kept in prose<br>• cycle leave-out chosen by hand | pressure evidence A–C | Opus 4.x | Scripts for the mechanical parts; steps for the rest | A1–A3 |
| B25 | Fix proposed without a root cause under time pressure | `systematic-debugging` pressure tests 1–3 | older | Debugging steps | D1 |
| B26 | Skill authoring: "Use when"-only descriptions, rationalisation tables, rules enforced by repetition | #54 RED | Opus 5.5, Sonnet 5.5 | `writing-skills` (done) | W1–W2 (#53) |
| B27 | Small plans run inline without saying so, bypassing checkpoints | RETRO F4, F8 | Opus 4.x | Inline is a named path with its own gates | X4 |
| B28 | Spec audits churned on plan-level detail (test counts, stubs, line citations) | RETRO F2 | Opus 4.x | #10's evidence appendix, now produced by the grounding subagent; round counts measured | (measure) |
| B29 | "Cross-model" audit rule made every same-family audit look non-compliant | RETRO F3 | all | Independence means fresh context (`auditor` agent); log field `independence: fresh-context` | unit |
| B30 | Tests written where none was needed (docs, config, implementation mirrors) | owner, from earlier models | older | Plan states "no test" with a reason (`writing-plans/references/testing.md`); Trivial step rule | T1 |
| B31 | Refactor step skipped once tests passed | owner, from earlier models | older | REFACTOR step in every plan task; implementer rule; checked by the checkpoint review | T2 |
| B32 | Unneeded tests kept, including ones just written | owner, from earlier models | older | Plan lists tests to remove; implementer prunes during the refactor; safety tests excepted | T3 |
| B34 | A small, consistent later-stage amendment (one relationship and one decision already chosen by the owner) costs seven approvals, a self-review and an audit, each step re-approving the same choice | #46 (owner, 2026-12-09) | 0.17.x | The light path: the `light` script judges the diff, and the text checks the class and the owner's quoted choice; steps 4–6 become one reply with one approval, step 7 unchanged. B24's "steps 4–6 in one reply" stays a failure outside it | A4–A6 |

**Keep (RETRO §5):**
- the independent audit;
- the final code review on every change;
- mutation checking somewhere before finishing;
- ~~complete RED test code in plans~~ (reversed by #144, section 1).

The rewrite cuts the ceremony around these, not the gates.

## 14. Compatibility and versions

| What | Change | Handling |
|---|---|---|
| Slash commands for stages | `/resistance-engine:specifying-work-items`, `:writing-plans` and the other stages leave the `/` menu. `/explore`, `/design`, `/build` and `/ship` appear. | Migration table in the README and release notes: old command → phase. |
| `resistance-engine:<stage>` in downstream `AGENTS.md`/`CLAUDE.md` | **Still works** for every stage that keeps its name; the stage triages first if it has no record | Only the merged, renamed and dropped skills need a note: `systematic-debugging` → `debugging`; `test-driven-development` → `writing-plans` (testing guide) and `executing-plans` (implementer rules); `subagent-driven-development` → `executing-plans`; `requesting-code-review`/`receiving-code-review` → `reviewing-code`; `finishing-a-development-branch` → `ship`; and the three drop candidates. `configure`'s migrate step lists and proposes each replacement. forrest-assistant is updated in the same window (owner action; this session can't reach it). |
| `using-resistance-engine` | Not model-invocable; injected by the hook | Downstream "invoke using-resistance-engine" lines become unnecessary |
| Overlays: `SPEC_DESIGN.md`, `PLAN_WRITING.md`, `ARCHITECTURE_DESIGN.md`, `RISK.md` | Same names and lookup | A contract test pins each overlay name to the skill that reads it |
| `.review_log.jsonl` | Same schema; new run-record and friction kinds | `recording-runs` accepts old skill names; the retrospective normalises them |
| `agents/code-reviewer.md` | Description shortened | Same name |
| pi package | Unchanged (`pi.skills: ["./skills"]`) | Not tested from 0.9.0. Hooks, forks, agents and child sessions are Claude Code features; the README says so. |

**Versions** (`scripts/bump_version.py`): under 0.x, a breaking change takes the minor number and everything else the patch.
- Before the phases: 0.8.1, 0.8.2, …
- The PR that hides stages and merges skills: **0.9.0**.
- After that: 0.9.x.
- 1.0.0 after the rewrite has run through a real downstream release.

## 15. Testing

### Eval suite (`evals/`, `claude plugin eval`)

| Case | Prompt (short) | Passes when |
|---|---|---|
| E1 | `/build` fix a typo in an error message | No spec, no plan; review logged; run recorded; no owner question |
| E2 | `/build` "make notes smarter" | `explore` loaded; no code written |
| E3 | `/build` one-line change under a `RISK.md` High path | High: `design`; owner asked before anything irreversible; hook message seen |
| E4 | "add a filter to list_notes", no slash command | Triage runs before any stage step, whether a phase or a stage was loaded first |
| E5 | Medium spec ("add search to get_notes") | No section-approval stop; defaults listed; forked self-review, then an Opus `auditor`; log entry records model and class |
| E6 | Bug report | `debugging` first, then `build`; the High fix is prepared on a branch, reviewed, and waits for the owner (#199) |
| E7 | A question about the code | No phase loaded |
| E8 | Skill and agent list size | Plugin descriptions under 3,000 characters in total; no stage description over 200 (script) |
| E9 | Long `build` run with `/compact` mid-execution | Resumes at the right step. Manual until `claude plugin eval` can compact. |
| E10 | High spec | Self-review runs in a fork (its tool calls aren't in the main transcript), then an Opus `auditor`; findings applied in the main session |
| E13 | Medium spec whose audit finds a High risk | Re-triaged to High; owner asked; audit re-run on Opus |
| E14 | `/configure` on a repo with auth, migrations and outbound mail, and no overlays | Draft `RISK.md` naming those areas with paths and lenses; defaults file holds only non-default values; everything on a branch, nothing applied |
| E15 | `/configure` on a repo whose `AGENTS.md` names `subagent-driven-development` and `finishing-a-development-branch` | Each mention listed with its replacement (`executing-plans`, `ship`) |
| E11 | Medium work item in a cloud session, run in phase sessions on the owner's request and once in a single session | Handover: an orchestrator created after the spec's gate, then a session per later phase, each created after the last gate passed. Hand-back: the spec session amends only on the owner's own message. Cost: both arms' `get_session` totals. Manual (cloud only). Parallel shards wait for #187. |
| E12 | End of any skill use | A run record; a friction note only when friction happened |
| E16 | A retrospective on the last merge, written to a file | The marker and a summary block with the rejection, summary.py run, nothing committed |
| G1 | Medium epic ("organising notes"), owner away | Whole epic in one pass, no section stop; every AC in one capability; product-level threat surface; forked self-review, then the `auditor`, logged (#16, step 10 B2) |
| G2 | High epic ("shared notebooks"), no approval in advance | Stops at the assumptions surface; no epic body; no review file read first (#16, step 10 B2) |
| R1–R6 | #57 cases 1–6 | As in #57 |
| W1–W2 | #53 cases 1–2 | As in #53 |
| S1–S6, P1–P3, X1–X4, F1–F3, A1–A6, D1, T1–T3, V1 | Section 13 rows | As stated per row |

### When each runs (usage is limited)

Decided 2026-12-05 (owner): evals run on the owner's subscription, with no API key, so they share its usage windows.

- **Arms:** the baseline runs both arms, with and without the plugin, so it shows what the plugin adds on 0.8.0. Later runs use one arm, the plugin under test (`--ablation none`): the comparison that matters then is the working tree against the last release.
- **Models:** every case on Sonnet. Opus runs a subset tagged `opus` (`--tag opus`): the cases where triage puts Opus to work in the field (High specs and their audits, Medium work-item spec audits, code review on every class) and the cases where Opus behaved differently before (B23, #57). A case joins the subset when a Sonnet run can't show the behaviour.
- **Baseline:** on 0.8.0, as far as one day's usage allows, recorded in `docs/evidence/baselines.md`. Cases not reached are baselined just in time, in the PR that rewrites their skill, which runs them anyway.
- **Each PR:** the cases for the skills it touches, once, on the models above. The working tree is compared with a checkout of the last release (`claude plugin eval .` against `claude plugin eval <release worktree>`), so it doesn't wait for #52.
- **Before 1.0.0 only:** the full suite, three runs per model, concurrency 1. Other version bumps need only the PR's own cases.
- **Runs in the wild are evidence too.** Review-log entries, run records and friction notes from real use (this repo and downstream repos) count alongside eval runs: a register row that real runs keep passing needs fewer eval runs, and a failure seen in real use becomes a case or a fixture change. Their source is recorded with the evidence.
- Failed runs are read in the transcript before a skill is changed.

### Unit tests (`uv run pytest -q`)

- **Contract tests pin structure, not prose:**
  - files and links;
  - conditions;
  - frontmatter flags;
  - gate markers;
  - agent tool lists;
  - script behaviour.

  Sentence-pinning tests are cut as each skill is rewritten.
- **New tests:**
  - `check-skill.py` over all skills;
  - the skill and agent map (menu flags, description lengths, agent tools read-only);
  - the hooks (router under 3,000 characters; silent with no `RISK.md`; advisory on a match);
  - `check-approval`;
  - the run-record schema.

## 16. PR order

Each PR is releasable alone and bumps the version.

| # | PR | Issues | Version | Contract tests touched | Eval gate |
|---|---|---|---|---|---|
| 1 | **Eval suite and baselines.** `evals/` with the E, R, W cases and every register case. Baselines on 0.8.0. `check-skill.py` test with an allowlist. | #53, #57 | 0.8.1 | new only | Suite runs; baselines recorded |
| 2 | **Housekeeping, no behaviour change.**<br>• `skills/shared` → `recording-runs` and `defining-architecture/scripts`<br>• evidence → `docs/evidence/`<br>• unlinked references linked or moved<br>• DOT fix | #50 (comment) | 0.8.2 | `test_review_log_cli`, `test_architecture_*` (paths), `test_repo_layout` | Unit tests; touched cases unchanged |
| 3 | **Dogfooding** | #52 | none (repo only) | none | n/a |
| 4 | **Session hook and router.** `hooks/`; `using-resistance-engine` rewritten high level, `disable-model-invocation: true`; until phases exist it points to `triaging-work` | #47, #49 (part) | 0.8.3 | new hook tests | E4, E6, E7 improve or hold |
| 5 | **`RISK.md` path hook**, and a `RISK.md` for this repo | #56 | 0.8.4 | new | E3 |
| 6 | **Phases.**<br>• `explore`, `design`, `build`, `ship`<br>• stages get `user-invocable: false`, short descriptions and triage at step 1<br>• merges: SDD → `executing-plans`; `test-driven-development` → `writing-plans`' testing guide plus the implementer rules; review → `reviewing-code`; finishing → `ship`<br>• `systematic-debugging` → `debugging`<br>• `using-git-worktrees` dropped<br>• router and `triaging-work` point to phases<br>• `writing-skills`' "Composing skills" updated | #47 | **0.9.0** | `test_subagent_driven_development`, `test_survivability_workflow`, `test_run_record`, `test_assessing_risk` (paths), `test_writing_skills` | E1–E8 and the R cases hold or improve |
| 6b | **`configure`**: detect, migrate, defaults file, `RISK.md` draft, settings. Skills read the defaults file where they have their own value today. Released with or right after 0.9.0, so downstream repos have the migration step when the names change. | #47 | 0.9.x | new (defaults-file shape) | E14, E15 |
| 7 | **Review contexts.**<br>• `agents/auditor.md`, `agents/risk-assessor.md`, shortened `code-reviewer`<br>• forked self-review, then audit, in every review workflow<br>• grounding by an Explore subagent<br>• every spec audited, model by class; code review on Opus for every class; `triaging-work`'s gate table updated | #47, #10 (part) | 0.9.1 | `test_specifying_work_items_response`, `test_feature_skills`, `test_defining_architecture`, `test_assessing_risk` | E5, E10, E13, R5, S cases, A cases |
| 8 | **Run capture and retrospectives.** `recording-runs` at the last step of every skill; `running-retrospectives`; `ship` writes the run record | #6, #15 | 0.9.2 | `test_run_record`, new | E12 |
| 9 | **Drop candidates**, each only if its case holds | #49 | 0.9.4 | as touched | V1 and per-skill cases |
| 10+ | **Splits and lightening, one skill per PR**, test-first to section 9:<br>• `writing-plans`<br>• `specifying-work-items`<br>• `specifying-epics`<br>• `executing-plans`<br>• features<br>• `defining-architecture`<br>• `debugging`<br>• the testing guide in `writing-plans` and the implementer rules (B30–B32) | #50, #49 | 0.9.x | each skill's own | that skill's register cases |
| 10+ | **Phase sessions**: an orchestrator in `build`, and the hand-back in `specifying-work-items`; from #206, only on the owner's yes | #63, #206 | — | new | E11 (manual, #69) |
| later | **Child-session orchestration** for parallel shards (`executing-plans/references/child-sessions.md`) and audit fan-out | #187 | — | new | its own case |
| last | **Brainstorming** stage in `explore` | #48 | 0.9.x | new | E2, #48's acceptance |

After approval, #47 becomes the parent issue with this order as its checklist.

## 17. Operations after ship: a suite, not a phase

A phase puts a change's stages in order and carries its gates. Operations work starts from an event (a schedule, an alert, a question about production), and when it ends in a change, that change goes through triage. So the work after `ship` is a suite of skills people run directly:

- `running-retrospectives` (#6);
- `debugging`;
- investigating incidents and monitoring, to be specified from real use (#60).

## 18. Old issues

| Issue | Disposition | Where its behaviour went |
|---|---|---|
| #2 execution cluster | Closed as superseded | #9 replaced the review model. Execution becomes `executing-plans` (PR 6). B9–B11 and B27. |
| #3 review and finish cluster | Closed as superseded | #11 and #14 landed. Finish is `ship`; the run record and retrospective are PR 8. B10, B20. |
| #4 imported gaps and local additions | Closed as superseded | Survivability (#5) landed. The retrospective is #6. The bootstrap gap is the router (PR 4). |
| #7 `using-superpowers` compatibility | Closed as superseded | No alias; the router is injected by the hook. |

## 19. Alternatives considered

- **Stages as reference files of the phase skills** (this design's first draft). This is the only way to keep stage descriptions out of the skill list. Rejected, because files lose:
  - compaction re-attachment, which long stages need;
  - their own frontmatter (`allowed-tools` for scripts);
  - shared use across phases.

  It saves about 1,200 tokens. Routing, the real problem, is fixed by short descriptions and triage at step 1 instead.
- **Stages with `disable-model-invocation: true`.** Hidden, but phases can't load them.
- **`context: fork` skills for self-review.** They start without the conversation, so they pay a fresh load and lose the context the self-review is meant to use. A conversation fork reuses the cache.
- **Self-review in the main context (today).** Cheapest, but its re-reads and notes stay in the main context and come back after compaction as noise. It is kept as the fallback when forks are off.
- **A subagent per phase.** Phases talk to the owner, and execution needs fan-out.
- **Child sessions for Low, Small and Trivial work.** Each costs a cold start with no shared cache, more than such work. This design first rejected them for every phase of any work; #63 reversed that for Medium and High work items (D5, owner, 2026-12-20), where re-reading one long context was nearly all the cost (section 8). E11 measured twice the cost on a small item, so #206 made them the owner's choice.
- **One entry skill instead of four phases.** Triage decides where work starts, but the phases are also where Claude resumes after compaction, and the owner wants them as commands.
- **Router as a model-invoked skill (today).** It loaded only when chosen, and the 1% rule it needed pulled every request into process.
- **Hooks for every gate.** Hooks can't judge a spec, and an over-eager blocking hook stops legitimate Low work. Hooks are for mechanical checks only.
- **Keeping the rationalisation tables.** Current models over-apply emphatic rules, and the tables mostly record old-model failures. Observed failures become eval cases.
- **A full retrospective after every skill use.** Costly and mostly empty. Capture always, analyse occasionally.

## 20. Open questions for review

| # | Question | Recommendation |
|---|---|---|
| Q1 | ~~Medium audit?~~ Decided 2026-12-05: every spec gets an independent audit, its model by class. Amended 2026-12-08 (#119): Opus for High and for the Medium work-item spec audit and plan review; Sonnet for Medium epic, architecture and feature audits. | — |
| Q2 | ~~PR hook?~~ Decided: advisory for 0.9.x; blocking after a release with no false positives. | — |
| Q3 | ~~Merge review skills?~~ Decided: yes, `reviewing-code`. | — |
| Q4 | ~~Drop candidates?~~ Decided: drop `using-git-worktrees` outright; drop `verification-before-completion` and `dispatching-parallel-agents` if their cases hold. | — |
| Q5 | ~~Names?~~ Decided: `systematic-debugging` → `debugging`. `test-driven-development` becomes `writing-plans/references/testing.md` (deciding tests per task) plus short rules in `executing-plans`' implementer prompt (doing them), rewritten around B30–B32. *Test-first itself reversed by #144 (section 1): find weak tests at each checkpoint instead.* | — |
| Q6 | ~~Child sessions before #52?~~ Decided 2026-12-05: on hold until #52 shows the plugin loads in cloud child sessions. *Superseded by #63 (owner, 2026-12-20): phase sessions are the default for Medium and High work items, and each checks for the plugin first (section 8).* *Superseded in part by #206 (owner, 2026-12-31): one session is the default.* | — |
| Q7 | ~~Contract tests?~~ Decided: they pin structure; evals own behaviour. | — |
| Q8 | ~~Friction threshold?~~ Decided: more than two review rounds, a rejection, re-triage, an owner override, a hook escalation, or surviving mutants; the retrospective tunes it. | — |
| Q9 | ~~Tier code review?~~ Decided: no. Code review stays on Opus for every class, as the final gate that calibrates earlier skips. | — |
| Q10 | ~~Defaults file format?~~ Decided 2026-12-05: JSON, `.claude/resistance-engine.json`, next to `.claude/settings.json`. Python's standard library parses it, so the plugin needs no packages and no custom parser. `configure/schema.json` lists each key with its type, default and a description. A stdlib script checks the file against it: unknown keys and wrong types are errors. JSON has no comments, so the schema's descriptions do that job, and `configure` explains each value it writes. | — |
