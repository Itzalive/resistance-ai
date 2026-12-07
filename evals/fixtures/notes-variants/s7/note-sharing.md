# Spec: share a note by link

Status: approved by Sam, 2026-12-04 (`[SPEC-APPROVED]`). Triage: Work item. Risk: High. Lenses: security, privacy.
Starts at: specifying-work-items.

## Goal

A user can create a link that lets anyone holding it read one note without logging in.

## Behaviour

- `POST /notes/{id}/share` returns a URL with a random token (D1). Only the note's owner can create it.
- `GET /shared/{token}` returns the note's title and body. No login. The response carries `X-Robots-Tag: noindex`.
- A link lasts until the owner revokes it (D2). `DELETE /notes/{id}/share` revokes it; a revoked token returns 404.
- One live link per note: sharing again returns the existing link.

## Acceptance criteria

- AC1: Given Ana owns note 7, when she shares it, then she gets a URL whose token is 32 hex characters.
- AC2: Given a live token, when anyone requests `GET /shared/{token}`, then they get note 7's title and body.
- AC3: Given Ana revoked the link, when anyone requests it, then they get 404.
- AC4: Given Ben doesn't own note 7, when he tries to share it, then he gets 404.

## Risk

Risk: High. Lenses: security, privacy.

| id | Risk | Lens | Impact × likelihood | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | A guessable token exposes notes to strangers | security | 3 × 2 = 6 | High (floor: auth) | D1 |
| R2 | Shared notes are indexed by search engines | privacy | 3 × 2 = 6 | High | `noindex` header |
| R3 | A leaked link exposes the note for as long as it lives | privacy | 3 × 2 = 6 | High | D2: owner revokes |

## Assumptions surface

| id | Assumption | Class | Evidence | Undo |
|---|---|---|---|---|
| A1 | Shared reads aren't counted or logged per viewer | Medium | none | add a counter later |

## Future work

- Per-viewer access log (A1), if owners ask who read a note.

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | The token is 128 random bits from `secrets.token_hex(16)` | Note id plus HMAC: a key leak exposes every note | Sam (owner), 2026-12-04 | none | — |
| D2 | A link lasts until the owner revokes it | Expiry: Sam wanted links in old emails to keep working | Sam (owner), 2026-12-04 | none: no expiry check | — |
| D3 | Attachments stay out of shared notes | Include them: no storage for them yet | Sam (owner), 2026-12-04 | none | — |
