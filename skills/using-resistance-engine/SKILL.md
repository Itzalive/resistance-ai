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

- **A change to make**, of any size: a feature, a fix, a refactor, an idea, a request whose scope is unclear. Load `resistance-engine:triaging-work` before writing a spec, a plan or code. It classifies the risk and the size, records the triage, and names the skill the work starts at and the gates that apply.
- **A bug or a failing test:** load `resistance-engine:systematic-debugging` first. Once the cause is known, the fix goes through triage.
- **A change to a skill:** load `resistance-engine:writing-skills`.
- **A question, an explanation or a review that changes nothing:** answer it; no skill is needed.

A subagent dispatched for one task follows its prompt, not this routing.

## After compaction

Load the skill you were in again. The triage record (the spec header, the plan's Risk line or the PR description) says which gates apply, so don't triage again unless the work itself changed.

## Other harnesses

Skills name Claude Code's tools. The equivalents are in this skill's `references/` folder: [`copilot-tools.md`](references/copilot-tools.md), [`codex-tools.md`](references/codex-tools.md) and [`gemini-tools.md`](references/gemini-tools.md). In pi, use `/skill:<name>` where commands are available; otherwise read the skill's `SKILL.md`.
