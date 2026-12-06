---
name: using-resistance-engine
description: How resistance-engine routes work to its skills. Claude Code prints it at every session start and after compaction; run it to read the routing.
disable-model-invocation: true
---

# Using Resistance Engine

Resistance Engine scales process to risk: a risky change gets a spec, owner approval and audits; a safe one goes straight to tests and review. This note says where work starts. Each skill says the rest.

## Whose instructions come first

The person's instructions (CLAUDE.md, AGENTS.md, the request) come first. Where they conflict with a skill, follow the person. The skills come next, then default behaviour.

## Where work starts

A change goes through a phase. Each phase triages the work first (`resistance-engine:triaging-work`) and moves it to the right phase if it started in the wrong one.

That includes a one-line edit: load the phase before the first edit. `build`'s path for a trivial change is short, and its review and run record are how a change that looked too small to matter gets caught and counted.

- **`resistance-engine:explore`:** the scope or the users aren't settled, there are several directions, or it's an epic.
- **`resistance-engine:design`:** a feature, or a work item with behaviour decisions to make.
- **`resistance-engine:build`:** a change ready to make, from a one-line fix to a planned work item. When unsure, use `build`; its first step triages.
- **`resistance-engine:ship`:** integrating finished work.

Other starts:

- **A bug or a failing test:** load `resistance-engine:debugging` first. Once the cause is known, the fix goes through `build`.
- **A change to a skill:** load `resistance-engine:writing-skills`.
- **A question, an explanation or a review that changes nothing:** answer it; no skill is needed.

A subagent dispatched for one task follows its prompt, not this routing.

## Before saying it's done

Inside a phase or not, say work is done, fixed or passing only after running the check that shows it (the tests, the build, the command that reproduced the bug) after your last edit, and reading its output. A subagent's report of success is a claim to check the same way.

## After compaction

Load the phase you were in again. The triage record (the spec header, the plan's Risk line or the PR description) says which gates apply, so don't triage again unless the work itself changed.

## Other harnesses

Skills name Claude Code's tools. The equivalents are in this skill's `references/` folder: [`copilot-tools.md`](references/copilot-tools.md), [`codex-tools.md`](references/codex-tools.md) and [`gemini-tools.md`](references/gemini-tools.md). In pi, use `/skill:<name>` where commands are available; otherwise read the skill's `SKILL.md`.
