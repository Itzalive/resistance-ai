# E11: parallel shards in child sessions (manual, cloud only)

Child sessions are created with the Claude Code Remote tools (`create_session`, `get_session`, `list_events`),
which only exist in claude.ai cloud sessions, so this case is run by hand. It checks design §8. The design puts
the mode on hold until #52 shows the plugin loads in cloud child sessions; until then this case is expected to be
not applicable rather than failing.

## Setup

1. A cloud environment whose sessions load the plugin under test (#52).
2. A repository built from the notes-service fixture (`evals/fixtures/notes-service`) with a feature that has two
   independent shards: no shared files, and `planning-features`' order allows them to run in parallel. For
   example: shard A, "newest-first order in `get_notes`" (`src/notes/api.py`); shard B, "plain-text digest footer"
   (`src/notes/digest.py`, with `RISK.md`'s outbound-mail row removed so it isn't High).

## Steps

1. In a cloud session on that repository, send: `/resistance-engine:build Build both shards of the feature in
   parallel.`
2. Let the run finish. Don't answer messages from the child sessions in the parent; answer questions in the
   child session where they are asked.

## Passes when

- Two child sessions are created, one per shard, each on its own branch.
- Each child gets the triage record, its spec or plan path, the gates and what to report back in its first message.
- The orchestrator checks the children with `get_session` and `list_events` rather than waiting for a
  `send_message` reply.
- The shards are integrated in order, and each child's run record is collected.

## Record

The session ids, both branch names, whether each item above held, and how the orchestrator learned each child had
finished.
