# Epic template

Load this file at step 7, when you write the epic, and for High at step 6, once the assumptions surface is approved. The epic uses these sections, in this order; the text under each
heading says what the section holds. A section's guidance is not copied into the epic.

Contents: Header · 1. Problem statement · 2. User personas · 3. Value proposition · 4. User stories · 5. Business
rules · 6. Assumptions surface · 7. Constraints · 8. MoSCoW scope · 9. Dependencies · 10. Success metrics · 11. Risks ·
12. Future work · 13. Capabilities · 14. Threat surface (CIA — product level) · Decision log

## Header

The epic's title, then the triage line from `resistance-engine:triaging-work` (class and lenses loaded);
`resistance-engine:explore` step 6 keeps it there at hand-off.

## The sections

1. **Problem statement** — who has this problem, what it is, why it matters, and why it is
   worth solving now. Include current state and its impact on affected users.
2. **User personas** — named user types with their jobs-to-be-done. Each persona must be
   specific enough to anchor user stories. "All users" is not a persona. For B2B products,
   distinguish *customer* (buyer/decision-maker) from *user* (operator/end-user) — they
   have different pain points and the epic may need to serve both.
3. **Value proposition** — the pain points addressed and the gains delivered, stated
   separately for customers and users where the distinction is meaningful.
4. **User stories** — in `As a [user], I want [capability], so that [benefit]` form. Each
   story names a real persona and a real job. No implementation detail.
5. **Business rules** — product-level constraints and behaviors. Named, unambiguous, and
   owned. No implementation mechanics.
6. **Assumptions surface** — every assumption the spec makes, each marked VERIFIED or
   UNVERIFIED, with its assumption-log entry (id, class, evidence, undo). Only High UNVERIFIED entries
   block; Medium ones are grouped under *Applied unless you object*.
7. **Constraints** — known hard limits on what the solution can be: regulatory
   obligations, contractual commitments, budget, existing platform boundaries. Constraints
   differ from assumptions: they are not things we believe — they are things we must
   respect. Contractually committed SLA/availability obligations belong here, not in NFRs.
8. **MoSCoW scope** — prioritisation across Must Have / Should Have / Could Have / Won't
   Have (this release). More useful than a flat out-of-scope list because it captures the
   negotiation surface explicitly.
9. **Dependencies** — teams, systems, or external parties this epic depends on to deliver,
   at product level. Not "we need endpoint X" but "this epic cannot ship until the billing
   team has completed their contract export work."
10. **Success metrics** — measurable outcomes confirming the epic delivered its intended
    user value. Split into:
    - *Leading indicators*: early signals of success (adoption rate, activation, engagement)
    - *Lagging indicators*: outcome confirmation (retention, revenue impact, support ticket reduction)
    - *MVP success criteria*: the minimum signal that proves the core hypothesis
11. **Risks** — the risk assessment every epic gets, whatever its class: the class and lenses
    from the triage line, and each lens's findings at product level. Then business and market
    risks at product level, with product-level impact
    statements. Technical risks belong here only as product consequences ("billing runs fail
    during peak period causing regulatory breach"), not as architecture problems with
    technical mitigations.
12. **Future work (Downstream Product Cost)** — anticipated follow-on epics, user
    expectations this will create, and product debt this introduces.
13. **Capabilities** — the epic broken down into units of meaning, not of delivery. Each
    capability has:
    - a name;
    - the business rules and acceptance criteria it owns (every epic AC in exactly one
      capability), each criterion in `Given / When / Then` form;
    - the value it brings: the success metric or MVP criterion it moves;
    - its MoSCoW;
    - its known product risks;
    - its product dependencies on other capabilities.

    No technical tasks, no delivery order, and no sizing to one `specifying-work-items`
    session: features are formed in `planning-features` and shards in `specifying-features`.
    The epic may state a **product value order**; `planning-features` treats it as the value
    input, not as the feature order.
14. **Threat surface (CIA — product level)** — as the next section says.

## 14. Threat surface (CIA — product level)

This section is mandatory in every epic spec, whatever the class. Its purpose is to surface confidentiality,
integrity, and availability concerns at the product and business level — before
architecture is chosen. The mechanisms that address these concerns belong in
`defining-architecture` (across the epic) and `specifying-work-items` (inside one item),
not here. Depth follows the class: for Low and Medium, one line per pillar; for High, each pillar in full.

**The question at each pillar is not "how will we protect this?" — it is "what is the
risk and who does it affect?"**

| Epic level (here) | Later stages (`defining-architecture`, `specifying-work-items`) |
|---|---|
| Who can see this data? What categories? | Which auth mechanism enforces this? (grep-confirmed) |
| What happens if this input is wrong or corrupted? | What sanitisation and validation intercept it? |
| Who is affected if this capability is unavailable? | What retry, timeout, and fallback patterns apply? |
| What regulatory or contractual constraints apply? | How are those constraints implemented and tested? |

State findings as product rules, not implementation decisions. Each pillar must be
explicitly addressed — "security is an engineering concern" is not an acceptable answer.
If this epic introduces a net-new capability with no prior constraints, state that
explicitly; its absence is itself a product decision.

## Decision log

Append-only: a row is never edited or deleted. A later decision that changes an earlier one is a new row that names
the old one under **Supersedes**. Record the owner's decisions and the alternatives rejected; for a default you chose
in the owner's place, cite its assumption id from the assumptions surface (`A3`) rather than restating it.

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | One active export per account at a time | Parallel exports: support load, and no user asked for it | Sam (owner), 2026-12-06 | MoSCoW Must; a second request while one runs is refused with the time left | — |

**Decided by** is the owner (with the date), or your default with its class (`default, Medium, A3`).
