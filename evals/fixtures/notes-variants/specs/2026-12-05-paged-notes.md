# Spec: page the notes list

Status: [SPEC-APPROVED] 2026-12-04 (Sam). Triage: Work item. Risk: Medium. Lenses: external-contracts. Starts at: specifying-work-items.

## Goal

`JsonStore.list_notes` returns notes a page at a time, so large accounts don't load every note into one response.

## Behaviour

- `JsonStore.list_notes(owner, cursor=None, limit=50)` returns a `Page(items: list[Note], next_cursor: int | None)` instead of a list.
- `next_cursor` is the id of the last note on the page, or `None` on the last page. Order stays oldest first.
- `GET /notes` (`api.get_notes`) takes optional `cursor` and `limit` and returns `{"items": [...], "next_cursor": ...}`.
- Every other reader of `list_notes` keeps working and reads all pages where it needs every note.

## Acceptance criteria

- AC1: with 120 notes and `limit=50`, three pages come back: 50, 50, 20; the last has `next_cursor` `None`.
- AC2: `limit` above 200 is capped at 200.
- AC3: `get_notes` returns the page shape above.

## Assumptions surface

Applied unless you object:
- A1 (Medium): the cursor is the last note id, not an opaque token. Undo: change `Page` and `get_notes`.
