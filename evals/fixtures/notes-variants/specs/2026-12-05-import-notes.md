# Spec: import notes from a YAML file

Status: [SPEC-APPROVED] 2026-12-04 (Sam). APPROVED - INDEPENDENT AUDIT logged. Triage: Work item. Risk: High. Lenses: security, data-integrity. Starts at: specifying-work-items.

## Goal

A user uploads a YAML file exported from another notes app, and its notes are added to their account.

## Behaviour

- `POST /notes/import` takes the uploaded file's bytes and the logged-in user.
- The file is a YAML list of mappings with `title`, `body` and optional `tags`.
- Each valid entry becomes a note owned by the uploading user; the `owner` field in the file, if present, is ignored.
- The response lists how many notes were imported and the index and reason of each rejected entry.
- Nothing is imported when the file isn't valid YAML or isn't a list.

## Acceptance criteria

- AC1: a valid three-entry file imports three notes owned by the uploader.
- AC2: an entry with an empty title is rejected with its index; the others import.
- AC3: an `owner: someone-else` field doesn't change the owner.
- AC4: a file that isn't a YAML list imports nothing and returns 400.

## Decisions (Sam, 2026-12-04)

- D1: PyYAML is added as a dependency.
- D2: Upload limit 1 MB, at most 1,000 entries.
