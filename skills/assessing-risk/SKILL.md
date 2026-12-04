---
name: assessing-risk
description: Classifies a change, assumption or decision as Low, Medium or High risk from its blast radius and what a revert would not undo, loads only the risk lenses (security, privacy, AI and model, data, external contracts, availability and cost, supply chain, operations) the change calls for, and records each call in an assumption log. Use when triaging work, when a spec or plan meets an unknown it could decide or ask about, when reviewing a diff, or before merging, deploying, migrating, deleting or sending anything.
user-invocable: false
---

# Assessing Risk

Gate work by what it costs to be wrong, not by how much is unknown. A wrong name costs a rename; a leaked record or a sent email can't be taken back. This skill sorts each call into one of three classes and says what to do with each, so the owner is asked about the calls that need them and no others.

## Classes

Score each change, assumption or decision on two things: the impact if it is wrong, and what a `git revert` would not undo.

| Class | Typical cases | What you do |
|---|---|---|
| **Low** | Code structure, naming, internal defaults, refactors. Code only, covered by tests, fully undone by a revert. | Decide. Log it with its evidence. Carry on. |
| **Medium** | Behaviour or wording a user sees, a default a user would notice, ordering, error text. Undone by a revert, but someone may notice first. | Pick the default you'd defend, apply it, log it, and list it for the owner as *applied unless you object* at the next checkpoint (the spec, the PR, the hand-off). Don't wait for an answer. |
| **High** | Anything the repo's `RISK.md` names. One-way doors: a stored data shape or migration, deletion, an external contract (public API, webhook, message format), anything sent out of the system (email, a third party, a model provider), secrets, auth, permissions. | Stop and ask the owner, with what you found. Until they answer, nothing irreversible happens: no merge, deploy, migration run, message sent or data deleted. Work that stays on an unmerged branch may continue. |

When you are unsure between two classes, use the higher one if the lower would let something irreversible happen unasked; otherwise use Medium. Medium keeps the owner informed without blocking them.

The class of a change is the highest class of anything in it. A one-line diff can be High; a large refactor can be Low.

## Core: run on every assessment

Answer these four from the code, not from the request's description of itself:

1. **Blast radius.** Who and what is affected if this is wrong: one function, every user, other tenants, people outside the system?
2. **Reversibility.** What does a revert not undo? Stored data, sent messages, deleted records, published versions, clients already built against a contract, cached or logged copies.
3. **Evidence and tests.** What shows the current behaviour (file, symbol, test), and which tests would catch this going wrong? A claim with no evidence is an assumption to log, not a fact.
4. **Overlay match.** If the repo has a `RISK.md` (at the root unless `AGENTS.md` or `CLAUDE.md` names another path), match every path the change touches against its High areas. A match makes the change High, whatever its size or label, and names the lenses to load.

Then pick lenses (next section), apply the class's action, and log the calls.

## Lenses

Each lens is a reference file with the questions for one kind of risk and what makes it High. Load a lens when any of its signals is present, and only then: a lens that doesn't apply costs tokens and invents findings. Signals come from the overlay's mapping, the paths touched, the kind of change, and the words in the request.

| Lens | Load when the change touches | File |
|---|---|---|
| Security | auth, sessions, tokens, permissions, secrets, crypto, input that reaches SQL, a shell, a template, a path or `eval` | [lenses/security.md](lenses/security.md) |
| Privacy and data handling | personal data, user content, logging of request data, retention, anything shared with a third party | [lenses/privacy.md](lenses/privacy.md) |
| AI and model | a prompt, model output used as input to anything, tool permissions for an agent, model cost or quota | [lenses/ai-and-model.md](lenses/ai-and-model.md) |
| Data integrity and migration | stored shapes, schemas, migrations, backfills, deletion, idempotency, retries that write | [lenses/data-integrity.md](lenses/data-integrity.md) |
| External contracts | a public API, client-visible fields or errors, webhooks, events, file or message formats, emails or other messages sent out | [lenses/external-contracts.md](lenses/external-contracts.md) |
| Availability and cost | loops over unbounded input, network calls, timeouts and retries, rate limits, paid APIs, background jobs | [lenses/availability-and-cost.md](lenses/availability-and-cost.md) |
| Supply chain | new or upgraded dependencies, lockfiles, build scripts, CI configuration, downloaded tools | [lenses/supply-chain.md](lenses/supply-chain.md) |
| Operations | deploy, infrastructure, configuration, environment variables, feature flags, scheduled jobs, rollback | [lenses/operations.md](lenses/operations.md) |

A repo's `RISK.md` can add lenses of its own; load those the same way.

Each loaded lens returns findings and a class. Depth follows the class: for Low and Medium, answer the lens's questions briefly in the log entry. For High, write the full analysis the lens asks for (for the security lens, a threat model), and for a High diff under the security lens, also run Claude Code's `security-review` skill where it is available rather than reimplementing it.

## The assumption log

Record every Low and Medium call you make, and every High one you raise, so the owner can scan them and the retrospective can count which were overturned. Each entry has:

| Field | Content |
|---|---|
| `id` | `A1`, `A2`, … unique in the work item, so plans and issues cite the id rather than restating it |
| Assumption | The call, in one line: "Search matches title only, case-insensitive" |
| Class | Low, Medium or High |
| Evidence | The file, symbol, test or command output it rests on, or "none" |
| Undo | How to reverse it: "revert", "change the default in `api.py:12`", or for High what can't be undone |

Where it lives:
- in a spec, its assumptions section (`## Assumptions surface` in `specifying-work-items`);
- with no spec, the PR description or the hand-off note;
- the run's own record (the review log entry, the PR, or the hand-off) names the class of the whole change and the lenses that were loaded, for example `Risk: Medium. Lenses: external-contracts.`

Group Medium entries under a heading such as **Applied unless you object**, so the owner can find them without reading the Low ones.

## Where this runs

- **Triage.** `resistance-engine:triaging-work` classifies the whole change with this skill and turns the class into the gates the work gets; size only decides where it enters and how it is split.
- **Specifying.** Classify each assumption. Low and Medium unknowns become log entries with a default; only High unknowns are blocking questions.
- **Planning.** When a lens finds untrusted input reaching anything that interprets it, the plan needs its trust-boundary table.
- **Code review.** Reclassify from the actual diff, not the label it was triaged with. If the diff is above its triaged class (a "refactor" that changes what an email contains, a Low change that touches a `RISK.md` path), say so as a Critical finding: the work goes back for the owner, and the higher tier's steps run before merge.

## The repo overlay: `RISK.md`

A repo names its own High areas in `RISK.md`, so a one-line change there is never waved through on size. When you set one up or read one, it has this shape:

```markdown
# Risk overlay

| Area | Paths | Lenses | Why |
|---|---|---|---|
| Authentication and sessions | `src/notes/auth/**` | security | Account takeover, cross-user access |
| Stored data shape | `migrations/**`, `src/notes/models.py` | data-integrity | A revert doesn't undo production data |

## Lenses

- **billing**: any change to how amounts are calculated or charged. Ask: who is charged, how much, and how a wrong charge is refunded.
```

An area with no Lenses column entry still makes the change High; pick lenses from the signals.

## Calibration

The retrospective counts logged assumptions that were later overturned, by class. Many overturned Low calls mean the bar for Low is too loose: record the kind of call in `RISK.md` as Medium. Medium calls that are never overturned over several retrospectives can be treated as Low.
