---
name: using-resistance-engine
description: How resistance-engine routes work to its skills. Claude Code prints it at every session start and after compaction; run it to read the routing.
disable-model-invocation: true
---

# Using Resistance Engine

Resistance Engine scales process to risk: a risky change gets a spec, owner approval and audits; a safe one goes straight to tests and review.

## Whose instructions come first

The person's instructions (CLAUDE.md, AGENTS.md, the request) come first, then the skills, then default behaviour.

Asking for a result ("write the epic", "merge it once the tests pass") doesn't waive a gate. On High work, still stop where the skill stops for their answer: they haven't seen the risk you found. Skip that stop only when they name it after you've told them the risk.

## How We Work

1. **Solve the problem, not just the ticket:** tie every slice to a verifiable outcome, or don't build it.
2. **Intent and freedom inside hard gates:** work from the goal, the *why* and the boundaries; judge the *how*; verification and review gates prove safety.
3. **Make deliberate trade-offs:** lay clean foundations where change is expensive; elsewhere, analyse only what the decision needs and take explicit, reversible shortcuts.
4. **Record the mental model:** log decisions, boundaries and accepted risks; sessions have amnesia and re-add cut scope.
5. **Keep artifacts evaluable:** if a spec or diff takes longer to verify than to produce, split it.
6. **Isolate risk and prove behaviour:** shard High-risk parts to own their interface contract, size security to the attacker, and prove behaviour with targeted tests and mutation evidence.

## Where work starts

A change goes through a phase. Each phase triages the work first (`resistance-engine:triaging-work`) and moves it if it started in the wrong one.

That includes a one-line edit: load the phase before the first edit. `build`'s path for a trivial change is short, and its review catches a change that only looked too small to matter.

- **`resistance-engine:explore`:** the scope or the users aren't settled, there are several directions, or it's an epic.
- **`resistance-engine:design`:** a feature, or a work item with behaviour decisions to make.
- **`resistance-engine:build`:** a change ready to make, from a one-line fix to a planned work item. When unsure, use `build`.
- **`resistance-engine:ship`:** integrating finished work.
- **A bug or a failing test:** load `resistance-engine:debugging` first. Once the cause is known, the fix goes through `build`.
- **A change to a skill:** load `resistance-engine:writing-skills`.
- **A question, an explanation or a review that changes nothing:** answer it; no skill is needed.

A subagent dispatched for one task follows its prompt, not this routing.

## After compaction

Load the phase you were in again. The triage record (spec header, plan Risk line or PR description) says which gates apply, so don't triage again unless the work itself changed.

## Other harnesses

Tool-name equivalents: [Copilot](references/copilot-tools.md), [Codex](references/codex-tools.md), [Gemini](references/gemini-tools.md). In pi, use `/skill:<name>`, or read the skill's `SKILL.md`.
