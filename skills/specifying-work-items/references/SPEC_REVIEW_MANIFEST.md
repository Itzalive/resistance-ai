---
title: "Default Spec Review Manifest"
description: "Shipped review procedure for the resistance-engine specifying-work-items skill."
version: 1.0
type: "agent_instruction"
required_dependencies: ["SPEC_RUBRIC.md"]
execution_mode: "strict_critical_assessment"
---

# Review Manifest

Contents: Default authority · Review posture · Required checks · Audit and workflow prerequisites · Output

You are executing the default self-review path for `specifying-work-items`.

## Default authority

1. Load the drafted spec.
2. Load the companion `SPEC_RUBRIC.md` in this directory.
3. If the repository provides a repo-root `SPEC_REVIEW_MANIFEST.md` or
   `SPEC_RUBRIC.md`, treat them as optional overlays which superseed previously loaded files.

## Review posture

Act as a cynical Senior Systems Architect. Your job is to find structural holes,
scope drift, contradictions, hidden complexity, and missing verification evidence that
should block planning.

## Required checks

- Verify the spec author physically grounded the draft in shell-read repository context
  before writing the spec body.
- Verify the spec includes `## Risk` with the class, the lenses loaded and their findings,
  and that the class matches the evidence: a change to a `RISK.md` area or a one-way door
  (stored shape, deletion, external contract, anything sent out) is High whatever its size.
- When the class is High under the security, privacy or AI and model lens, verify the spec
  includes `## Threat Model (CIA)` covering confidentiality, integrity, and availability
  through concrete stress-test vectors instead of generic headings.
- Verify every trust rule (how untrusted text is escaped, quoted as data, capped or parsed) names every place it
  applies: each reader that puts untrusted text into a model prompt, each producer that writes into a block a model
  reads, each parser of that text, and each other place that interprets it (a query, a shell, a template, a file
  path). A rule stated once for "all input", with its places left to the plan, is a rejection.
- Verify every claimed defensive mechanism is backed by repository evidence (file path,
  symbol, grep output, or command result). If the proof is missing, reject instead of
  accepting a plausible security narrative.
- Verify the main body is human-readable, concise, and non-repetitive, and that a
  reviewer can recover the business rules and key mechanics before reading later
  audit detail.
- Verify the spec surfaces assumptions, each with an id, class, evidence and undo, and any
  blocking constraints in the most relevant implementation sections when proof is missing.
  Reject a Low or Medium assumption raised as a blocker, and a High one decided without
  the owner.
- Verify the spec ends with `## Decision log` in the format of `spec-template.md` in this directory
  (append-only; columns id, Decision, Alternatives rejected, Decided by, Gates or thresholds, Supersedes): every owner
  decision, and every default that changes a gate or threshold, is a row; a changed decision is a new row naming the
  one it supersedes; a default cites its assumption id rather than restating it; and a main-body rule that applies a
  decision cites its id.
- Verify supporting sections deepen audit or verification detail without becoming
  the first place critical behavior appears.
- Verify the workflow preserves shard evaluation results, source-of-truth sync,
  and append-only work item updates when scope shifts. Do not require standalone
  workflow headings in the spec body unless an overlay explicitly makes them
  implementation-relevant.
- Verify the spec includes `## Must not change`: for work on existing code, criteria `MNC1`…`n` in
  `Given / When / Then`, each one behaviour of today's code with concrete values, confirmed by the grounding report
  (a criterion that today's code doesn't satisfy is a rejection); for work with no existing code, "None".
- Verify the spec includes a future work section.
- Verify the spec describes empirical verification against the real codebase rather
  than relying on memory.
- Verify acceptance criteria are in explicit `Given / When / Then` form and only
  verify rules already stated in the main body.
- Verify abstract terms are unpacked immediately with concrete meaning. For
  synchronization, projection, event-driven, or state-driven work, that means
  the main body names the source, target, trigger, mapping rules, state rules,
  and replay/retry/failure behavior.
- Verify every term that a rule, gate or acceptance criterion depends on is defined
  once, in terms an agent can apply to the repository (a path, a prefix, a count, a
  state). For each such term, test its edge cases against the definition: empty,
  overlapping, and outside the scope. A term whose edge case the definition does not
  settle is a rejection.
- For an amendment to an approved spec: verify each superseded decision-log row is unchanged, each new row names
  what it supersedes, every section that cited a superseded id now follows the new row, and the header's status says
  the spec is amended and waiting for (or has) the owner's sign-off. Grade the amended sections, not the whole spec.
- Grade the spec against every checkbox in `SPEC_RUBRIC.md`.

## Audit and workflow prerequisites

Do not approve a spec for planning unless the workflow records or enforces:
- source-of-truth sync completion before planning handoff
- the post-fix consistency check
- the independent audit requirement: a fresh-context reviewer that did not
  draft the spec, with `reviewer_model` and `independence` logged
- `.review_log.jsonl` recording of review outcomes
- the rule that rejected specs may not proceed to plan writing

These are workflow controls, not mandatory spec-body headings.
If a section can be deleted without changing what an implementer builds, tests, or
verifies, it does not belong in the work item body.

## Output

- `[SPEC-APPROVED]` when the spec is sound and ready for planning.
- `[SPEC-REJECTED]` when any required gate fails.

On rejection, state the failed criterion and the exact correction needed.
If ambiguity prevents a binary decision, reject and state the exact question that must
be answered before planning may continue.
