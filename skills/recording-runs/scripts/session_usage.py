"""The tokens a Claude Code session used, read from its transcript (#185). Standard library only.

A session's transcript is `<projects>/<slug>/<session id>.jsonl`, with its subagents' transcripts in
`<session id>/subagents/` beside it. Only counts, times, model names and agent types are copied out of them: never
text, tool input, descriptions, paths or the session id itself (spec R7).

Each log line counts the messages no earlier line counted, whose ids a cursor file in the session's folder keeps. To
write a line: `find_session`, `read_usage`, append the line, then `record_line`, holding a lock from `read_usage` to
`record_line`. The caller owns the lock; `make_folder` gives it somewhere to put one.

An OSError on a file that should be readable or writable reaches the caller. When it comes from `read_usage` the line
goes without `usage`, since a partial count would look like a whole one.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Iterable, Mapping, NamedTuple

SESSION_VARIABLE = "CLAUDE_CODE_SESSION_ID"
CONFIG_VARIABLE = "CLAUDE_CONFIG_DIR"
CURSOR_NAME = "resistance-engine-usage.json"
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

    def make_folder(self) -> Path:
        """The session's folder, made when it is missing: a session has none before its first subagent."""
        self.folder.mkdir(exist_ok=True)
        return self.folder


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


class Cursor(NamedTuple):
    """What the session's lines have counted so far."""
    counted: frozenset[str]  # message ids
    skipped: frozenset[str]  # hashes of the malformed lines already warned about
    through: str  # the latest message time counted
    ts: str  # the latest `ts` of a line
    lines: frozenset[str]  # hashes of the lines with that `ts`, which several lines can share


class Logged(NamedTuple):
    """A log line of the session that carries `usage`."""
    ts: str
    through: str
    hash: str


class Reading(NamedTuple):
    usage: dict[str, object] | None  # what a log line stores, or None when it can't be told
    warnings: list[str]
    before: Cursor | None  # what was counted before this reading
    new: frozenset[str]  # ids of the messages in usage
    unreported: frozenset[str]  # hashes of the malformed lines the warnings speak of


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


def line_hash(entry: Mapping[str, object]) -> str:
    """The same for an entry about to be written and for the line read back."""
    return digest(json.dumps(entry, sort_keys=True).encode("ascii"))


def logged_lines(session: Session, logs: Iterable[Path]) -> list[Logged]:
    found = []
    for log in logs:
        try:
            raw_lines = log.read_bytes().split(b"\n")
        except FileNotFoundError:
            continue
        for raw in raw_lines:
            if session.hash.encode("ascii") not in raw:
                continue
            try:
                entry = json.loads(raw)
            except (ValueError, RecursionError):
                continue
            usage = entry.get("usage") if isinstance(entry, dict) else None
            if (isinstance(usage, dict) and usage.get("session") == session.hash
                    and when(entry.get("ts")) and when(usage.get("through"))):
                found.append(Logged(entry["ts"], usage["through"], line_hash(entry)))
    return found


def load_cursor(session: Session) -> tuple[Cursor | None, bool]:
    """The saved cursor, or None and whether there is one that can't be used."""
    try:
        saved = json.loads((session.folder / CURSOR_NAME).read_bytes())
    except FileNotFoundError:
        return None, False
    except (OSError, ValueError, RecursionError):
        return None, True
    if not isinstance(saved, dict) or not when(saved.get("through")) or not when(saved.get("ts")):
        return None, True
    hashes = [saved.get(name) for name in ("counted", "skipped", "lines")]
    if not all(isinstance(value, list) and all(isinstance(item, str) for item in value) for value in hashes):
        return None, True
    counted, skipped, lines = map(frozenset, hashes)
    return Cursor(counted, skipped, saved["through"], saved["ts"], lines), False


def is_behind(cursor: Cursor, logged: list[Logged]) -> bool:
    """Whether the logs hold a line the cursor doesn't know of, as after a failed write (R20). A line older than the
    cursor's isn't one: two calls can append out of `ts` order."""
    through, ts = when(cursor.through), when(cursor.ts)
    return any(when(line.through) > through or when(line.ts) > ts
               or (when(line.ts) == ts and line.hash not in cursor.lines) for line in logged)


def caught_up(cursor: Cursor | None, logged: list[Logged], messages: Mapping[str, Message]) -> Cursor | None:
    """The cursor the logs vouch for: every message up to their latest end counts as counted, and so do the ids a
    cursor that is only behind holds. A late message among them is lost (AR10), but none is counted twice."""
    if not logged:
        return None
    known = [cursor] if cursor else []
    through = max((state.through for state in [*logged, *known]), key=when)
    ts = max((state.ts for state in [*logged, *known]), key=when)
    lines = {line.hash for line in logged if when(line.ts) == when(ts)}
    end = when(through)
    earlier = {message_id for message_id, message in messages.items() if message.moment <= end}
    return Cursor(
        counted=frozenset(earlier).union(*(state.counted for state in known)),
        skipped=frozenset().union(*(state.skipped for state in known)),
        through=through,
        ts=ts,
        lines=frozenset(lines).union(*(state.lines for state in known if when(state.ts) == when(ts))),
    )


def read_usage(session: Session, logs: Iterable[Path]) -> Reading:
    """What the session's next line counts: every message no earlier line counted, by id. `logs` are the log
    folder's two logs, which show whether the cursor is behind and stand in for it when it can't be used."""
    cursor, damaged = load_cursor(session)
    logged = logged_lines(session, logs)
    files, messages, skipped = scan(session)
    if cursor is None or is_behind(cursor, logged):
        cursor = caught_up(cursor, logged, messages)
    counted, reported = (cursor.counted, cursor.skipped) if cursor else (frozenset(), frozenset())
    new = {message_id: message for message_id, message in messages.items() if message_id not in counted}
    unreported = [line for line in skipped if line.hash not in reported]
    unread = skipped_text(len(unreported)) if unreported else ""

    warnings = ["review-log: the session's usage cursor is damaged; using the logs instead"] if damaged else []
    usage = None
    if not messages:
        reason = "the transcript has no message that can be read"
        warnings.append(no_usage(f"{reason} ({unread})" if unread else reason))
    elif not new and any(line.trailing for line in unreported):  # a changed format must not look like zero (R21)
        warnings.append(no_usage(f"no new message can be read ({unread})"))
    else:
        start = cursor.through if cursor else None
        ends = [message.time for message in new.values()] + ([start] if start else [])
        usage = summed(session, files, list(new.values()), start, max(ends, key=when))
        if unread:
            warnings.append(f"review-log: {unread}; usage leaves them out")
    return Reading(usage, warnings, cursor, frozenset(new), frozenset(line.hash for line in unreported))


def record_line(session: Session, reading: Reading, entry: Mapping[str, object]) -> None:
    """Move the cursor past the line just written. A line without `usage` counted nothing, so its messages wait for
    the next one (AC17); only its malformed lines are noted, so that they are warned about once."""
    usage = entry.get("usage")
    if usage is None:
        if reading.before is not None and reading.unreported:
            save_cursor(session, reading.before._replace(skipped=reading.before.skipped | reading.unreported))
        return
    ts, lines, none = entry["ts"], frozenset([line_hash(entry)]), frozenset()
    before = reading.before or Cursor(none, none, usage["through"], ts, none)
    if when(ts) == when(before.ts):
        lines |= before.lines
    elif when(ts) < when(before.ts):  # a call that began earlier appended later
        ts, lines = before.ts, before.lines
    save_cursor(session, Cursor(before.counted | reading.new, before.skipped | reading.unreported,
                                usage["through"], ts, lines))


def save_cursor(session: Session, cursor: Cursor) -> None:
    """Through a rename, so that no reader sees half a file."""
    text = json.dumps({name: sorted(value) if isinstance(value, frozenset) else value
                       for name, value in cursor._asdict().items()})
    handle, temporary = tempfile.mkstemp(dir=session.make_folder(), prefix=CURSOR_NAME)
    try:
        with open(handle, "w", encoding="utf-8") as out:
            out.write(text)
        os.replace(temporary, session.folder / CURSOR_NAME)
    except BaseException:
        os.unlink(temporary)
        raise
