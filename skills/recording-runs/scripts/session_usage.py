"""The tokens a Claude Code session used, read from its transcript (#185). Standard library only.

A session's transcript is `<projects>/<slug>/<session id>.jsonl`, with its subagents' transcripts in
`<session id>/subagents/` beside it. Only counts, times, model names and agent types are copied out of them: never
text, tool input, descriptions, paths or the session id itself (spec R7).

An OSError on a file that should be readable reaches the caller, which writes its line without `usage`: a partial
count would look like a whole one.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Mapping, NamedTuple

SESSION_VARIABLE = "CLAUDE_CODE_SESSION_ID"
CONFIG_VARIABLE = "CLAUDE_CONFIG_DIR"
# The name each count has on a log line, and in the transcript. The log names are a stored format.
COUNTS = {
    "input": "input_tokens",
    "output": "output_tokens",
    "cache_read": "cache_read_input_tokens",
    "cache_write": "cache_creation_input_tokens",
}
SYNTHETIC = "<synthetic>"  # Claude Code's own notices, which no model wrote
LABEL_LIMIT = 100
MAIN = 0  # the main thread's place in a scan's files; subagents follow it
# Only what every supported Python's fromisoformat reads, once a trailing Z is an offset.
TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{3}([0-9]{3})?)?"
                  r"(Z|[+-][0-9]{2}:[0-9]{2})")


class Session(NamedTuple):
    id: str
    transcript: Path

    @property
    def folder(self) -> Path:
        return self.transcript.with_name(self.id)

    @property
    def hash(self) -> str:
        """What a log line calls the session, since the logs can be public (D24)."""
        return digest(self.id.encode("utf-8", "surrogateescape"))[:12]


class Message(NamedTuple):
    moment: datetime
    time: str  # as the transcript writes it
    model: str
    tokens: tuple[int, ...]  # in COUNTS order
    file: int  # its place in the scan's files


class Skipped(NamedTuple):
    """A transcript line that can't be read as the message it may be."""
    hash: str
    trailing: bool  # no message follows it in its file


class Scan(NamedTuple):
    files: list[Path]  # the main transcript, then the subagents'
    messages: dict[str, Message]  # by message id
    skipped: list[Skipped]


class Reading(NamedTuple):
    usage: dict[str, object] | None  # what a log line stores, or None when it can't be told
    warnings: list[str]


def digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def when(text: object) -> datetime | None:
    if not isinstance(text, str) or not TIME.fullmatch(text):
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:  # the 31st of February
        return None


def is_label(value: object) -> bool:
    """Whether a name from the transcript is short, one-line text that may go into a log."""
    return isinstance(value, str) and 0 < len(value) <= LABEL_LIMIT and value.isprintable()


def find_session(environ: Mapping[str, str] = os.environ) -> tuple[Session | None, str | None]:
    """The session the environment names, or None with a warning when it names one that can't be used. In another
    harness it names none, which needs no warning. The transcript is found by its name, never by the working
    directory, so a call from a worktree finds it (AC12)."""
    session_id = environ.get(SESSION_VARIABLE)
    if not session_id:
        return None, None
    config = environ.get(CONFIG_VARIABLE)
    projects = (Path(config) if config else Path.home() / ".claude") / "projects"
    folders = projects.iterdir() if projects.is_dir() else ()
    found = [path for folder in folders if (path := folder / f"{session_id}.jsonl").is_file()]
    if len(found) == 1:
        return Session(session_id, found[0]), None
    reason = f"{len(found)} transcripts have this session's name" if found else "this session has no transcript"
    return None, no_usage(reason)


def no_usage(reason: str) -> str:
    return f"review-log: {reason}; the line has no usage"


def read_message(raw: bytes, session_id: str, file: int) -> tuple[str, Message] | None:
    """The message a transcript line belongs to, with its id, or None for a line that isn't one of the session's
    messages. Raises ValueError for one that can't be told or lacks something a message needs."""
    try:
        line = json.loads(raw)
    except RecursionError as error:
        raise ValueError("nested too deeply") from error
    if not isinstance(line, dict) or line.get("type") != "assistant":
        return None
    owner, message = line.get("sessionId"), line.get("message")
    if isinstance(owner, str) and owner != session_id:  # history copied from another session (R3)
        return None
    if not isinstance(message, dict):
        raise ValueError("no message")
    message_id, model, usage = message.get("id"), message.get("model"), message.get("usage")
    if model == SYNTHETIC:
        return None
    moment = when(line.get("timestamp"))
    tokens = tuple(usage.get(name) for name in COUNTS.values()) if isinstance(usage, dict) else ()
    counted = tokens and all(type(n) is int and n >= 0 for n in tokens)  # a bool is an int to isinstance
    if (owner != session_id or moment is None or not isinstance(message_id, str) or not message_id
            or not is_label(model) or not counted):
        raise ValueError("incomplete message")
    return message_id, Message(moment, line["timestamp"], model, tokens, file)


def scan(session: Session) -> Scan:
    """Every message of the session once. One on several lines or in several files (a fork copies its parent's)
    takes its earliest line's time and file; on a tie, the main thread's, which is read first."""
    files = [session.transcript, *sorted((session.folder / "subagents").glob("agent-*.jsonl"))]
    messages: dict[str, Message] = {}
    skipped = []
    for file, path in enumerate(files):
        unread, last = [], -1  # (line number, hash) of each line skipped; the last message's line number
        with path.open("rb") as lines:  # bytes split at \n alone: JSON text may hold other line separators
            for number, raw in enumerate(lines):
                if not raw.strip():
                    continue
                try:
                    found = read_message(raw, session.id, file)
                except ValueError:
                    unread.append((number, digest(raw.strip())))
                    continue
                if found is None:
                    continue
                last = number
                message_id, message = found
                if message_id not in messages or message.moment < messages[message_id].moment:
                    messages[message_id] = message
        skipped += [Skipped(line_hash, number > last) for number, line_hash in unread]
    return Scan(files, messages, skipped)


def agent_type(transcript: Path) -> str:
    try:
        meta = json.loads(transcript.with_suffix(".meta.json").read_bytes())
    except (OSError, ValueError, RecursionError):
        return "unknown"
    name = meta.get("agentType") if isinstance(meta, dict) else None
    return name if is_label(name) else "unknown"


def by_model(messages: list[Message]) -> dict[str, dict[str, int]]:
    return {model: dict(zip(COUNTS, map(sum, zip(*(m.tokens for m in messages if m.model == model)))))
            for model in sorted({m.model for m in messages})}


def summed(session: Session, files: list[Path], messages: list[Message], start: str | None, end: str) -> dict:
    """The `usage` of a log line that counts these messages."""
    threads: dict[int, list[Message]] = {}
    for message in sorted(messages):
        threads.setdefault(message.file, []).append(message)
    main = threads.pop(MAIN, [])
    agents = sorted((agent_type(files[file]), thread[0].moment, file) for file, thread in threads.items())
    return {
        "session": session.hash, "from": start, "through": end, "main": by_model(main),
        "subagents": [{"agent_type": name, "models": by_model(threads[file])} for name, _, file in agents],
    }


def skipped_text(count: int) -> str:
    return f"{count} transcript line{'s' * (count != 1)} can't be read"


def read_usage(session: Session) -> Reading:
    """The session's usage so far."""
    files, messages, skipped = scan(session)
    if not messages:
        reason = "the transcript has no message that can be read"
        return Reading(None, [no_usage(reason + (f" ({skipped_text(len(skipped))})" if skipped else ""))])
    usage = summed(session, files, list(messages.values()), None, max(messages.values()).time)
    return Reading(usage, [f"review-log: {skipped_text(len(skipped))}; usage leaves them out"] if skipped else [])
