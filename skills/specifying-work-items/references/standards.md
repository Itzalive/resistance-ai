---
title: "Spec Standards"
description: "Architechtural philosophy to be applied when writing specs"
version: 1.0
type: "agent_instruction"
execution_mode: "strict_critical_assessment"
---

# Specification Architectural Standards

This document defines the philosophical and architectural standards that must be applied during the Brainstorming and Spec Design phase.

## 1. Risk and the threat model
Load `resistance-engine:assessing-risk` and classify the work item and each assumption. It loads only the lenses the change calls for (security, privacy, AI and model, data integrity, external contracts, availability and cost, supply chain, operations); each lens says what to check and what makes a finding High. Record the class, lenses and findings in `## Risk`.

Write the full `## Threat Model (CIA)` when the class is High under the security, privacy or AI and model lens. For Low and Medium work, the lens findings in `## Risk` are enough; an unbounded list or a missing timeout is a finding with a default (a cap, a timeout) logged as an assumption, not a blocker.

## 2. Future Work (Downstream Cost)
Architecture is about measuring future debt. When designing a spec, consider the follow-on work items it creates:
- **Anticipate follow-on work**: Identify tasks, bugs, and enhancements likely to be created as a result. List them in the spec so they can influence architecture decisions.
- **Design for work item cost**: A design that produces many high-priority or high-effort future work may be more expensive than it appears. Prefer designs that keep follow-on work decomposable, low-risk, and independently deliverable.
- **Value vs. future debt**: Weigh the immediate value of a design choice against the downstream work items burden it creates. A simpler design with fewer work items often has a better cost/value ratio than a "complete" design that defers complexity into a long tail of work items.
- **Surface hidden dependencies**: If a design requires future work items before the feature is end-to-end usable, make that explicit so the full scope is visible upfront.

## 3. Sharding & Refactor Isolation
Do not default to monolithic specs. Complex specs have a drastically higher likelihood of causing cascading failures during execution.
* **Mitigate Complexity:** If a spec cannot be fully executed and tested within a standard context window, it must be sharded.
* **Isolate Refactoring:** If a feature requires modifying existing architecture, do not bundle the refactor with the new feature. Separate the prerequisite refactoring into its own distinct, purely structural spec to reduce risk.
* **Sub-Work Items:** If you shard a spec, you must create in the work item system a new item linked to the parent item to secure the remaining work.

## 4. Post-Fix Consistency Check
When resolving a review failure, a fix applied to the prose description must also be manually reflected in:
* Pseudocode and flow comments.
* Acceptance criteria and Given/When/Then tables.
* Fields Changed / Files Changed definitions.
Circular review rounds are almost always caused by fixing a flaw in one section but leaving stale, contradictory text in another.
