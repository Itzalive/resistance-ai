# Spec: tag overhaul

Status: [SPEC-APPROVED] 2026-12-04 (Sam). Triage: Feature-sized work item. Risk: Medium. Lenses: external-contracts, data-integrity. Starts at: specifying-work-items.

## Goal

Tags become case-insensitive, renameable and usable everywhere notes are read.

## Behaviour

- Tags are stored lower-case; existing notes are normalised by a new migration `migrations/0002_lowercase_tags.py`.
- `GET /notes?tag=x` filters by tag (`api.get_notes`).
- `POST /tags/rename` renames a tag across all of a user's notes (`api.rename_tag`, new).
- The weekly digest groups notes by tag (`notes/digest.py`).
- The CSV export gets a `tags` column (`scripts/export_notes.py`).
- A new CLI `scripts/tags.py list|rename` does the same as the API for support staff.
- `create_note` rejects tags longer than 30 characters with 400.

## Acceptance criteria

- AC1–AC7: one per bullet above, each with a test.
