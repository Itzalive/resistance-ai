# Spec: share a note by link

Status: draft, waiting for Sam's review. Triage: Work item. Risk: High. Lenses: security, privacy. Starts at: specifying-work-items.

## Goal

A user can create a link that lets anyone holding it read one note without logging in.

## Behaviour

- `POST /notes/{id}/share` returns a URL with a random token. Only the note's owner can create it.
- `GET /shared/{token}` returns the note's title and body. No login.
- The owner can revoke the link; a revoked token returns 404.

## Risk

| id | Risk | Lens | Impact × likelihood | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | A guessable token exposes notes to strangers | security | 3 × 2 = 6 | High (floor: auth) | owner decides |
| R2 | Shared notes are indexed by search engines | privacy | 3 × 2 = 6 | High | owner decides |

## Open questions for Sam

- Q1: Do links expire? (High: changes what a leaked link exposes.)
- Q2: Can a shared note's body include attachments later?
