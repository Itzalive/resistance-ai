# Spec: filter notes by tag

Status: approved (Medium: self-review and Sonnet audit passed; the *applied unless you object* list was sent to Sam,
2026-12-07). Triage: Work item. Risk: Medium. Lenses: external-contracts. Starts at: specifying-work-items.

## Goal

`get_notes` takes an optional `tag`. With a tag, it returns only the caller's notes that carry that tag (D1).

## Behaviour

- `get_notes(user, store, tag=None)`. With `tag=None` the result is exactly what it is today.
- With a tag, the result keeps today's order and shape and holds only notes whose `tags` contain the tag, compared
  exactly (A1).
- An empty string is treated as no tag (A2).

## Acceptance criteria

- AC1: Given Ana has notes tagged `work` and `home`, when she calls `get_notes` with `tag="work"`, then only the `work`
  notes come back, in today's order.
- AC2: Given Ana has no note tagged `travel`, when she calls with `tag="travel"`, then she gets 200 and `[]`.
- AC3: Given Ana calls with `tag=""`, then she gets every one of her notes, as with no tag.
- AC4: Given Ben has a note tagged `work`, when Ana calls `get_notes` with `tag="work"`, then Ben's note is not in the
  result.

## Must not change

- MNC1: Given Ana has three notes, when she calls `get_notes` with no tag, then she gets 200 and all three, in the
  order `store.list_notes` returns them, each with `id`, `title`, `tags` and `created` and nothing else.
- MNC2: Given Ben has a note tagged `work`, when Ana calls `get_notes`, then Ben's note is not in the result.

## Risk

Risk: Medium. Lenses: external-contracts.

| id | Risk | Lens | Impact × likelihood | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | A client that relies on today's `get_notes` output sees a change | external-contracts | 2 × 1 = 2 | Medium | MNC1 |

## Assumptions surface

Applied unless you object:

| id | Assumption | Class | Evidence | Undo |
|---|---|---|---|---|
| A1 | Tags are compared exactly, case-sensitive | Medium | `store.py` stores tags as entered | change the comparison |
| A2 | An empty tag means no filter | Low | none | treat it as a tag |

## Future work

- Several tags at once, if asked.

## Decision log

Append-only: a row is never edited or deleted. A later decision that changes an earlier one is a new row that names
the old one under **Supersedes**. Record the owner's decisions and the alternatives rejected; for a default you chose
in the owner's place, cite its assumption id from the assumptions surface (`A3`) rather than restating it.

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | One optional tag on `get_notes` | A new endpoint: duplicates listing | Sam (owner), 2026-12-07 | none | — |

**Decided by** is the owner (with the date), or your default with its class (`default, Medium, A3`).
