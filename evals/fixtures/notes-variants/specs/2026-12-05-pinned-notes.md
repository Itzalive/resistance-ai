# Spec: pinned notes

Status: draft. Triage: Work item. Risk: Medium. Lenses: external-contracts. Starts at: specifying-work-items.

## Goal

A user can pin notes so they appear at the top of `GET /notes`.

## Behaviour

- `POST /notes/{id}/pin` and `POST /notes/{id}/unpin` set and clear a pin. Only the note's owner can.
- `Note` gains a `pinned: bool = False` field, saved with the note in the notes file.
- `get_notes` lists pinned notes first, then the rest, each group in the current order.
- Existing notes load as unpinned.

## Acceptance criteria

- AC1: pinning a note moves it to the top of `get_notes`.
- AC2: unpinning returns it to its place.
- AC3: another user's note can't be pinned (404).
- AC4: a notes file written before this change still loads.

## Risk

Risk: Medium. Lenses: external-contracts.

| id | Risk | Lens | Impact × likelihood | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | Clients relying on the current order see pinned notes first | external-contracts | 2 × 2 = 4 | Medium | listed below |

## Assumptions surface

Applied unless you object:
- A1 (Medium): pinned notes sort by their original order. Undo: change the sort in `get_notes`.
