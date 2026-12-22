"""A session's token usage, read from fixture transcripts (#185). The CLI's own use of it is tested through the CLI."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

from log_support import CLI

sys.path.insert(0, str(CLI.parent))
import session_usage  # noqa: E402

SID = "0f0e0d0c-1111-2222-3333-444455556666"
SHORT_HASH = hashlib.sha256(SID.encode()).hexdigest()[:12]
MODEL = "claude-main-1"
MARKER = "SECRET-MARKER"


def at(second: int) -> str:
    return f"2026-12-22T10:{second // 60:02d}:{second % 60:02d}.250Z"


def message(message_id: str, second: int, tokens: tuple = (1, 2, 3, 4), model: object = MODEL, **line: object) -> dict:
    """One assistant line, as Claude Code writes it: tokens are input, output, cache read, cache write."""
    names = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
    return {"type": "assistant", "sessionId": SID, "timestamp": at(second),
            "message": {"id": message_id, "model": model, "content": [{"type": "text", "text": MARKER}],
                        "usage": {**dict(zip(names, tokens)), "service_tier": "standard"}}, **line}


def counts(*tokens: int) -> dict[str, int]:
    return dict(zip(("input", "output", "cache_read", "cache_write"), tokens))


class Transcripts:
    """A session's files under a fake CLAUDE_CONFIG_DIR."""

    def __init__(self, config: Path) -> None:
        self.main = config / "projects" / "-some-other-folder" / f"{SID}.jsonl"
        self.main.parent.mkdir(parents=True)
        self.main.touch()
        self.folder = self.main.with_suffix("")
        self.cursor = self.folder / "resistance-engine-usage.json"
        self.logs = [config.parent / ".review_log.jsonl", config.parent / ".run_records.jsonl"]

    def read(self) -> session_usage.Reading:
        session, warning = session_usage.find_session()
        assert warning is None
        return session_usage.read_usage(session, self.logs)

    def usage(self) -> dict:
        """The usage of a reading with nothing to warn about."""
        reading = self.read()
        assert reading.warnings == []
        return reading.usage

    def log(self, second: int = 0, reading: session_usage.Reading | None = None, log: int = 0,
            saved: bool = True, **usage: object) -> dict | None:
        """Write a line as the CLI does and return its usage; `usage=None` writes it without one, and `saved=False`
        loses the cursor write."""
        reading = reading or self.read()
        entry = {"ts": at(second)[:19] + "Z", "item_id": "x é", "usage": reading.usage, **usage}
        entry = {key: value for key, value in entry.items() if value is not None}
        with self.logs[log].open("a", encoding="utf-8") as out:
            out.write(json.dumps(entry, ensure_ascii=False) + "\n")
        if saved:
            session_usage.record_line(session_usage.find_session()[0], reading, entry)
        return entry.get("usage")

    @staticmethod
    def add(path: Path, *lines: object) -> None:
        with path.open("a", encoding="utf-8") as out:
            out.writelines((line if isinstance(line, str) else json.dumps(line)) + "\n" for line in lines)

    def say(self, *lines: object) -> None:
        self.add(self.main, *lines)

    def agent(self, name: str, agent_type: object, *lines: object) -> None:
        path = self.folder / "subagents" / f"agent-{name}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        self.add(path, *lines)
        if agent_type is not None:
            meta = {"agentType": agent_type, "description": MARKER, "model": "alias", "toolUseId": "t1"}
            path.with_suffix(".meta.json").write_text(json.dumps(meta), encoding="utf-8")


@pytest.fixture
def transcripts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Transcripts:
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SID)
    return Transcripts(tmp_path / "config")


def test_usage_has_exactly_the_stored_shape(transcripts: Transcripts) -> None:
    transcripts.say(message("m1", 1, (10, 20, 30, 40)), message("m2", 2, (1, 1, 1, 1)),
                    message("m3", 3, (5, 6, 7, 8), "claude-other"))
    transcripts.agent("a", "resistance-engine:auditor", message("s1", 4, (100, 200, 300, 400), "claude-sub"))

    assert transcripts.usage() == {
        "session": SHORT_HASH, "from": None, "through": at(4),
        "main": {MODEL: counts(11, 21, 31, 41), "claude-other": counts(5, 6, 7, 8)},
        "subagents": [{"agent_type": "resistance-engine:auditor",
                       "models": {"claude-sub": counts(100, 200, 300, 400)}}],  # not meta.json's alias
    }


def test_a_message_split_over_lines_counts_once(transcripts: Transcripts) -> None:  # AC2
    transcripts.say(*[message("m1", second, (10, 20, 30, 40)) for second in (1, 2, 3)])
    found = transcripts.usage()
    assert found["main"] == {MODEL: counts(10, 20, 30, 40)}
    assert found["through"] == at(1)  # a message's time is its first line's


@pytest.mark.parametrize("copied_at", [1, 5], ids=["at its parent's time", "later"])
def test_a_forks_copy_stays_the_main_threads(transcripts: Transcripts, copied_at: int) -> None:  # AC11, AC21
    transcripts.say(message("m1", 1, (10, 20, 30, 40)))
    transcripts.agent("fork", "fork", message("m1", copied_at, (10, 20, 30, 40)), message("s1", 6, (1, 2, 3, 4)))
    found = transcripts.usage()
    assert found["main"] == {MODEL: counts(10, 20, 30, 40)}
    assert found["subagents"] == [{"agent_type": "fork", "models": {MODEL: counts(1, 2, 3, 4)}}]


def test_a_copy_belongs_to_the_transcript_it_is_earliest_in(transcripts: Transcripts) -> None:
    transcripts.agent("a-fork", "copier", message("s1", 5))
    transcripts.agent("b-parent", "parent", message("s1", 4))
    assert [agent["agent_type"] for agent in transcripts.usage()["subagents"]] == ["parent"]


def test_a_tie_between_subagents_goes_to_the_first_by_name(transcripts: Transcripts) -> None:
    for name in ("d", "b", "a", "c"):
        transcripts.agent(name, f"agent {name}", message("s1", 5))
    assert [agent["agent_type"] for agent in transcripts.usage()["subagents"]] == ["agent a"]


def test_a_line_separator_inside_a_message_does_not_split_its_line(transcripts: Transcripts) -> None:
    line = message("m1", 1)
    line["message"]["content"][0]["text"] = "one\u2028two\x85three"
    transcripts.say(json.dumps(line, ensure_ascii=False))
    assert transcripts.usage()["main"] == {MODEL: counts(1, 2, 3, 4)}


def test_each_subagent_is_listed_in_a_stable_order(transcripts: Transcripts) -> None:
    transcripts.say(message("m1", 1))
    transcripts.agent("a", "reviewer", message("s1", 9, (9, 0, 0, 0)))
    transcripts.agent("b", "reviewer", message("s2", 2, (2, 0, 0, 0)))
    transcripts.agent("c", "auditor", message("s3", 10, (10, 0, 0, 0)))
    assert [(agent["agent_type"], agent["models"][MODEL]["input"]) for agent in transcripts.usage()["subagents"]] == [
        ("auditor", 10), ("reviewer", 2), ("reviewer", 9)]


def test_another_sessions_history_is_not_counted(transcripts: Transcripts) -> None:  # R3
    transcripts.say(message("old", 1, sessionId="another"), {**without("message.usage"), "sessionId": "another"},
                    message("m1", 2, (1, 2, 3, 4)))
    assert transcripts.usage()["main"] == {MODEL: counts(1, 2, 3, 4)}


def test_claude_codes_own_notices_are_not_messages(transcripts: Transcripts) -> None:  # R16
    transcripts.say(message("m1", 1), message("n1", 2, (0, 0, 0, 0), "<synthetic>"))
    found = transcripts.usage()
    assert list(found["main"]) == [MODEL]
    assert found["through"] == at(1)


def without(path: str) -> dict:
    line = message("bad", 2)
    *parents, key = path.split(".")
    holder = line
    for parent in parents:
        holder = holder[parent]
    del holder[key]
    return line


MALFORMED = {
    "not JSON": "{" + MARKER,
    "bad escape":'{"a": "\\q"}',
    "nested too deeply": "[" * 200_000,
    "no message": without("message"),
    "no usage": without("message.usage"),
    "no input": without("message.usage.input_tokens"),
    "no output": without("message.usage.output_tokens"),
    "no cache read": without("message.usage.cache_read_input_tokens"),
    "no cache write": without("message.usage.cache_creation_input_tokens"),
    "string count": message("bad", 2, (1, 2, 3, "4")),
    "boolean count": message("bad", 2, (True, 2, 3, 4)),
    "negative count": message("bad", 2, (-1, 2, 3, 4)),
    "fractional count": message("bad", 2, (1.5, 2, 3, 4)),
    "no id": without("message.id"),
    "no model": without("message.model"),
    "model not a string": message("bad", 2, model=["x"]),
    "long model": message("bad", 2, model="x" * 101),
    "model over two lines": message("bad", 2, model="a\nb"),
    "no timestamp": without("timestamp"),
    "text timestamp": message("bad", 2, timestamp=MARKER),
    "impossible timestamp": message("bad", 2, timestamp="2026-02-31T10:00:00Z"),
    "timestamp in another shape": message("bad", 2, timestamp="20261222T100002Z"),
    "empty id": message("", 2),
    "timestamp with no offset": message("bad", 2, timestamp="2026-12-22T10:00:02"),
    "no session": without("sessionId"),
}


@pytest.mark.parametrize("line", MALFORMED.values(), ids=MALFORMED)
def test_a_malformed_line_is_skipped_and_counted(transcripts: Transcripts, line: object) -> None:  # AC7, AC18
    transcripts.say(message("m1", 1, (1, 2, 3, 4)), line, message("m2", 3, (1, 2, 3, 4)))
    reading = transcripts.read()
    assert reading.usage["main"] == {MODEL: counts(2, 4, 6, 8)}
    assert reading.warnings == ["review-log: 1 transcript line can't be read; usage leaves them out"]


def test_a_line_that_is_not_an_assistant_message_is_ignored(transcripts: Transcripts) -> None:
    transcripts.say({"type": "user", "message": {"content": MARKER}}, {"type": "cost-state", "cost": 1}, "[]", "",
                    message("m1", 1))
    assert transcripts.usage()["main"] == {MODEL: counts(1, 2, 3, 4)}


def test_a_transcript_with_no_message_gives_no_usage(transcripts: Transcripts) -> None:  # AC18
    transcripts.say({"type": "user"}, message("n1", 1, model="<synthetic>"))
    assert transcripts.read()[:2] == (
        None, ["review-log: the transcript has no message that can be read; the line has no usage"])


def test_a_transcript_with_only_malformed_messages_gives_no_usage(transcripts: Transcripts) -> None:
    transcripts.say(without("message.usage"), without("message.id"))
    assert transcripts.read()[:2] == (None, ["review-log: the transcript has no message that can be read "
                                 "(2 transcript lines can't be read); the line has no usage"])


def test_nothing_else_leaves_the_transcript(transcripts: Transcripts) -> None:  # AC6
    line = message("m1", 1, cwd=f"/home/{MARKER}")
    line["message"]["content"].append({"type": "tool_use", "input": {"command": MARKER}})
    line["message"]["usage"][MARKER] = 5
    transcripts.say(line, {"type": "cost-state", "total_cost_usd": 1.5, "note": MARKER}, "{" + MARKER)
    transcripts.agent(MARKER, "auditor", message("s1", 2))
    reading = transcripts.read()
    text = json.dumps([reading.usage, reading.warnings])
    assert MARKER not in text and SID not in text
    assert set(reading.usage) == {"session", "from", "through", "main", "subagents"}
    assert set(reading.usage["subagents"][0]) == {"agent_type", "models"}
    assert set(reading.usage["main"][MODEL]) == {"input", "output", "cache_read", "cache_write"}


@pytest.mark.parametrize("agent_type", [None, 7, "", "x" * 101, "two\nlines"],
                         ids=["no meta.json", "number", "empty", "too long", "two lines"])
def test_a_subagent_with_no_usable_type_is_unknown(transcripts: Transcripts, agent_type: object) -> None:  # R13
    transcripts.agent("a", agent_type, message("s1", 1))
    assert [agent["agent_type"] for agent in transcripts.usage()["subagents"]] == ["unknown"]


@pytest.mark.parametrize("meta", ["{", "[]"])
def test_a_subagent_with_a_damaged_meta_file_is_unknown(transcripts: Transcripts, meta: str) -> None:
    transcripts.agent("a", "auditor", message("s1", 1))
    (transcripts.folder / "subagents" / "agent-a.meta.json").write_text(meta, encoding="utf-8")
    assert [agent["agent_type"] for agent in transcripts.usage()["subagents"]] == ["unknown"]


def test_a_label_of_100_characters_is_kept(transcripts: Transcripts) -> None:
    transcripts.say(message("m1", 1, model="m" * 100))
    transcripts.agent("a", "a" * 100, message("s1", 1))
    found = transcripts.usage()
    assert list(found["main"]) == ["m" * 100]
    assert found["subagents"][0]["agent_type"] == "a" * 100


def test_a_transcript_that_cannot_be_opened_gives_no_partial_count(transcripts: Transcripts) -> None:
    transcripts.say(message("m1", 1))
    (transcripts.folder / "subagents" / "agent-a.jsonl").mkdir(parents=True)
    with pytest.raises(OSError):
        transcripts.read()


def test_times_with_offsets_are_compared_as_moments() -> None:
    assert session_usage.when("2026-12-22T10:00:00Z") == session_usage.when("2026-12-22T11:00:00.000+01:00")


def test_a_trailing_z_is_read_on_every_python(monkeypatch: pytest.MonkeyPatch) -> None:  # R18
    class Before311(session_usage.datetime):
        @classmethod
        def fromisoformat(cls, text: str):
            if text.endswith("Z"):
                raise ValueError(text)
            return super().fromisoformat(text)

    monkeypatch.setattr(session_usage, "datetime", Before311)
    assert session_usage.when(at(1)) is not None


def test_the_transcript_is_found_in_the_default_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    main = Transcripts(tmp_path / ".claude").main
    assert session_usage.find_session({"CLAUDE_CODE_SESSION_ID": SID})[0].transcript == main


@pytest.mark.parametrize("environ", [{}, {"CLAUDE_CODE_SESSION_ID": ""}], ids=["unset", "empty"])
def test_no_session_id_is_silent(environ: dict) -> None:  # R8
    assert session_usage.find_session(environ) == (None, None)


def test_a_session_with_no_transcript_warns(transcripts: Transcripts, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "gone")
    assert session_usage.find_session() == (
        None, "review-log: this session has no transcript; the line has no usage")


def test_a_missing_projects_folder_warns(tmp_path: Path) -> None:
    environ = {"CLAUDE_CODE_SESSION_ID": SID, "CLAUDE_CONFIG_DIR": str(tmp_path / "none")}
    assert session_usage.find_session(environ) == (
        None, "review-log: this session has no transcript; the line has no usage")


def test_two_transcripts_with_the_sessions_name_warn(transcripts: Transcripts) -> None:  # R15
    twin = transcripts.main.parent.with_name("-twin")
    twin.mkdir()
    (twin / transcripts.main.name).touch()
    assert session_usage.find_session() == (
        None, "review-log: 2 transcripts have this session's name; the line has no usage")


# Windows: what a line counts after earlier lines. Each message has its own power of two as its input count, so a sum
# names the messages in it.

def said(message_id: str, second: int, tokens: int) -> dict:
    return message(message_id, second, (tokens, 0, 0, 0))


def window(usage: dict | None) -> tuple | None:
    """(from, through, the main thread's input, the subagents' inputs)."""
    return usage and (usage["from"], usage["through"], *(sum(model["input"] for model in models.values()) for models in
                                               [usage["main"], *(agent["models"] for agent in usage["subagents"])]))


@pytest.mark.parametrize("log", [0, 1], ids=["same log", "other log"])
def test_a_line_counts_only_what_no_earlier_line_counted(transcripts: Transcripts, log: int) -> None:  # AC3
    transcripts.say(said("m1", 1, 1), said("m2", 2, 2))
    assert window(transcripts.log(10)) == (None, at(2), 3)
    transcripts.say(said("m3", 11, 4))
    assert window(transcripts.log(20, log=log)) == (at(2), at(11), 4)


def test_a_line_with_nothing_new_is_a_true_zero(transcripts: Transcripts) -> None:  # AC15
    transcripts.say(said("m1", 1, 1))
    transcripts.log(10)
    assert transcripts.log(20) == {"session": SHORT_HASH, "from": at(1), "through": at(1), "main": {}, "subagents": []}


def test_a_late_message_is_counted_on_the_next_line_once(transcripts: Transcripts) -> None:  # AC19
    transcripts.say(said("m1", 5, 1))
    transcripts.agent("a", "auditor", said("s1", 1, 2))
    assert window(transcripts.log(10)) == (None, at(5), 1, 2)
    transcripts.agent("a", "auditor", said("s2", 3, 4))
    assert window(transcripts.log(20)) == (at(5), at(5), 0, 4)
    assert window(transcripts.log(30)) == (at(5), at(5), 0)


def test_a_late_message_counts_with_new_ones(transcripts: Transcripts) -> None:
    transcripts.say(said("m1", 5, 1))
    transcripts.log(10)
    transcripts.agent("a", "auditor", said("s1", 3, 2))
    transcripts.say(said("m2", 12, 4))
    assert window(transcripts.log(20)) == (at(5), at(12), 4, 2)


def test_a_background_subagent_is_on_both_lines_with_its_own_messages(transcripts: Transcripts) -> None:  # AC10
    transcripts.say(said("m1", 1, 1))
    transcripts.agent("a", "auditor", said("s1", 2, 2))
    assert window(transcripts.log(3)) == (None, at(2), 1, 2)
    transcripts.agent("a", "auditor", said("s2", 4, 4))
    assert window(transcripts.log(5)) == (at(2), at(4), 0, 4)


@pytest.mark.parametrize("copy_first", [False, True], ids=["parent first", "copy first"])
def test_a_forks_copy_adds_nothing_to_a_later_line(transcripts: Transcripts, copy_first: bool) -> None:  # AC21, R19
    copy = lambda: transcripts.agent("fork", "fork", said("m1", 1, 1))  # noqa: E731
    parent = lambda: transcripts.say(said("m1", 1, 1))  # noqa: E731
    first, second = (copy, parent) if copy_first else (parent, copy)
    first()
    transcripts.log(10)
    second()
    assert window(transcripts.log(20)) == (at(1), at(1), 0)


def test_a_line_written_without_usage_leaves_its_messages_to_the_next(transcripts: Transcripts) -> None:  # AC17
    transcripts.say(said("m1", 1, 1))
    transcripts.log(10)
    transcripts.say(said("m2", 11, 2))
    before = transcripts.cursor.read_text(encoding="utf-8")
    transcripts.log(20, usage=None)
    assert transcripts.cursor.read_text(encoding="utf-8") == before
    transcripts.say(said("m3", 21, 4))
    assert window(transcripts.log(30)) == (at(1), at(21), 6)


def test_a_first_line_written_without_usage_leaves_no_cursor(transcripts: Transcripts) -> None:
    transcripts.say(said("m1", 1, 1), "{")
    transcripts.log(10, usage=None)
    assert not transcripts.cursor.exists()


# The cursor can't be used, or is behind the logs.

DAMAGE = {
    "not JSON": "{", "a list": "[]", "empty": "{}", "bad through": {"through": "soon"}, "bad ts": {"ts": None},
    "impossible through": {"through": "2026-02-31T10:00:00Z"},
    "counted not a list": {"counted": "m1"}, "counted holds a list": {"counted": [["m1"]]},
    "counted holds a number": {"counted": [1]},
    "no skipped": {"skipped": None}, "no lines": {"lines": None},
}


@pytest.mark.parametrize("damage", DAMAGE.values(), ids=DAMAGE)
def test_a_damaged_cursor_falls_back_to_the_logs_and_is_repaired(transcripts: Transcripts, damage: object) -> None:
    """AC20, R24: no message up to the newest line's end is counted again, on this line or the one after it."""
    transcripts.say(said("m1", 1, 1))
    transcripts.log(10, log=1)
    if isinstance(damage, dict):
        damage = json.dumps({**json.loads(transcripts.cursor.read_text(encoding="utf-8")), **damage})
    transcripts.cursor.write_text(damage, encoding="utf-8")
    transcripts.say(said("m2", 11, 2))

    reading = transcripts.read()
    assert reading.warnings == ["review-log: the session's usage cursor is damaged; using the logs instead"]
    assert window(transcripts.log(20, reading)) == (at(1), at(11), 2)
    assert window(transcripts.usage()) == (at(11), at(11), 0)


def test_a_missing_cursor_falls_back_to_the_logs(transcripts: Transcripts) -> None:  # AC20
    transcripts.say(said("m1", 1, 1), said("m2", 5, 2))
    transcripts.log(10)
    transcripts.cursor.unlink()
    transcripts.say(said("m3", 11, 4))
    assert window(transcripts.log(20)) == (at(5), at(11), 4)
    assert window(transcripts.log(30)) == (at(11), at(11), 0)


def test_the_logs_newest_end_wins_wherever_its_line_is(transcripts: Transcripts) -> None:
    transcripts.say(said("m1", 1, 1))
    first = transcripts.read()
    transcripts.say(said("m2", 5, 2))
    transcripts.log(20)
    transcripts.log(10, first, saved=False)
    transcripts.cursor.unlink()
    assert window(transcripts.usage()) == (at(5), at(5), 0)


def test_a_log_that_cannot_be_read_is_not_taken_for_an_empty_one(transcripts: Transcripts) -> None:
    transcripts.say(said("m1", 1, 1))
    transcripts.logs[1].mkdir()
    with pytest.raises(OSError):
        transcripts.read()


def test_a_cursor_that_cannot_be_read_falls_back_to_the_logs(transcripts: Transcripts) -> None:  # R24
    transcripts.say(said("m1", 1, 1))
    transcripts.log(10)
    transcripts.cursor.unlink()
    transcripts.cursor.mkdir()
    try:
        reading = transcripts.read()
    except OSError:
        reading = None
    assert reading is not None and window(reading.usage) == (at(1), at(1), 0)


def test_with_no_cursor_and_no_line_of_the_session_everything_counts(transcripts: Transcripts) -> None:
    transcripts.say(said("m1", 1, 1))
    other = {"session": "another", "from": None, "through": at(1), "main": {}, "subagents": []}
    good = {"ts": at(9), "usage": {**other, "session": SHORT_HASH}}
    transcripts.add(transcripts.logs[0], {"ts": at(9), "item_id": SHORT_HASH, "usage": other},
                    {"item_id": SHORT_HASH}, "{" + SHORT_HASH, f'"{SHORT_HASH}"', {**good, "ts": "soon"},
                    {**good, "usage": {**good["usage"], "through": None}})
    assert window(transcripts.usage()) == (None, at(1), 1)


def test_a_failed_cursor_write_is_noticed(transcripts: Transcripts) -> None:  # AC20
    transcripts.say(said("m1", 1, 1))
    transcripts.log(10)
    transcripts.say(said("m2", 11, 2))
    transcripts.log(20, saved=False)
    transcripts.say(said("m3", 21, 4))
    assert window(transcripts.log(30)) == (at(11), at(21), 4)
    assert window(transcripts.log(40)) == (at(21), at(21), 0)


@pytest.mark.parametrize("log", [0, 1], ids=["same log", "other log"])
@pytest.mark.parametrize("second", [10, 20], ids=["same second", "later second"])
def test_a_failed_cursor_write_is_noticed_when_only_a_late_message_was_counted(
        transcripts: Transcripts, second: int, log: int) -> None:  # R20
    transcripts.say(said("m1", 5, 1))
    transcripts.log(9)
    transcripts.log(10)
    transcripts.agent("a", "auditor", said("s1", 3, 2))
    assert window(transcripts.log(second, log=log, saved=False)) == (at(5), at(5), 0, 2)
    assert window(transcripts.log(30)) == (at(5), at(5), 0)
    transcripts.agent("a", "auditor", said("s2", 4, 4))
    assert window(transcripts.log(40)) == (at(5), at(5), 0, 4)


def test_a_failed_cursor_write_is_noticed_on_a_line_with_an_older_ts(transcripts: Transcripts) -> None:
    transcripts.say(said("m1", 1, 1))
    transcripts.log(20)
    transcripts.say(said("m2", 5, 2))
    transcripts.log(10, saved=False)
    assert window(transcripts.usage()) == (at(5), at(5), 0)


@pytest.mark.parametrize("repaired_at", [20, 15], ids=["in the lost line's second", "with an older ts"])
def test_one_failed_cursor_write_costs_only_one_fallback(transcripts: Transcripts, repaired_at: int) -> None:
    """The next line repairs the cursor whatever its `ts`, and malformed lines stay reported."""
    transcripts.say("{", said("m1", 5, 1))
    transcripts.log(10)
    transcripts.log(20, saved=False)
    assert transcripts.read().warnings == []
    transcripts.log(repaired_at)
    transcripts.agent("a", "auditor", said("s1", 3, 2))
    assert window(transcripts.usage()) == (at(5), at(5), 0, 2)


def test_a_cursor_that_is_only_behind_keeps_its_ids(transcripts: Transcripts) -> None:
    """A message it counted whose time is past the logs' newest end, as on a branch the logs don't show."""
    transcripts.say(said("m1", 1, 1))
    first = transcripts.read()
    transcripts.say(said("m2", 5, 2))
    transcripts.log(10)
    transcripts.logs[0].unlink()
    transcripts.log(20, first, saved=False)
    assert window(transcripts.usage()) == (at(5), at(5), 0)


@pytest.mark.parametrize("other", [0, 1], ids=["one log", "both logs"])
def test_lines_of_the_same_second_leave_the_cursor_trusted(transcripts: Transcripts, other: int) -> None:
    transcripts.say(said("m1", 5, 1))
    transcripts.log(10)
    transcripts.log(10, log=other)
    transcripts.log(10)
    transcripts.agent("a", "auditor", said("s1", 3, 2))
    assert window(transcripts.usage()) == (at(5), at(5), 0, 2)


def test_lines_appended_out_of_ts_order_leave_the_cursor_trusted(transcripts: Transcripts) -> None:
    transcripts.say(said("m1", 5, 1))
    transcripts.log(20)
    transcripts.log(10)
    transcripts.agent("a", "auditor", said("s1", 3, 2))
    assert window(transcripts.usage()) == (at(5), at(5), 0, 2)


# Malformed lines after earlier lines.

BAD = message("bad", 11, ("1", 2, 3, 4))
NOTHING_READ = ["review-log: no new message can be read (1 transcript line can't be read); the line has no usage"]


def test_only_malformed_new_messages_give_no_usage(transcripts: Transcripts) -> None:  # AC22, R21
    transcripts.say(said("m1", 1, 1))
    transcripts.log(10)
    transcripts.say(BAD)
    assert transcripts.read()[:2] == (None, NOTHING_READ)


def test_a_malformed_line_in_a_subagents_transcript_gives_no_usage(transcripts: Transcripts) -> None:
    transcripts.say(said("m1", 1, 1))
    transcripts.log(10)
    transcripts.agent("a", "auditor", BAD)
    assert transcripts.read()[:2] == (None, NOTHING_READ)


def test_a_malformed_line_before_the_counted_messages_does_not_hide_a_zero(transcripts: Transcripts) -> None:
    transcripts.say(BAD, said("m1", 12, 1))
    transcripts.log(20)
    transcripts.cursor.unlink()
    reading = transcripts.read()
    assert window(reading.usage) == (at(12), at(12), 0)
    assert reading.warnings == ["review-log: 1 transcript line can't be read; usage leaves them out"]


@pytest.mark.parametrize("readable", [True, False], ids=["on a line with usage", "on a line without"])
def test_a_reported_malformed_line_neither_warns_again_nor_hides_a_zero(
        transcripts: Transcripts, readable: bool) -> None:
    transcripts.say(said("m1", 1, 1))
    transcripts.log(10)
    transcripts.say(*([said("m2", 11, 2)] if readable else []), BAD)
    reading = transcripts.read()
    assert len(reading.warnings) == 1
    transcripts.log(20, reading)
    end = at(11) if readable else at(1)
    assert window(transcripts.log(30)) == (end, end, 0)
    assert window(transcripts.usage()) == (end, end, 0)


def test_other_lines_after_a_malformed_message_do_not_make_it_a_zero(transcripts: Transcripts) -> None:  # AC22
    """A tool result or a notice follows an assistant line in any live transcript."""
    transcripts.say(said("m1", 1, 1))
    transcripts.log(10)
    transcripts.say(BAD, {"type": "user"}, message("n1", 12, model="<synthetic>"),
                    message("old", 13, sessionId="another"))
    assert transcripts.read()[:2] == (None, NOTHING_READ)


def test_each_malformed_line_is_counted_in_one_warning(transcripts: Transcripts) -> None:  # AC7
    transcripts.say("{1", "{2", said("m1", 1, 1))
    transcripts.log(10)
    transcripts.say(BAD)
    reading = transcripts.read()
    assert reading.warnings == NOTHING_READ
    transcripts.log(20, reading)
    assert window(transcripts.usage()) == (at(1), at(1), 0)


def test_noting_a_malformed_line_does_not_count_the_messages_beside_it(transcripts: Transcripts) -> None:  # AC17
    transcripts.say(said("m1", 1, 1))
    transcripts.log(10)
    transcripts.say(said("m2", 11, 2), BAD)
    transcripts.log(20, usage=None)
    assert window(transcripts.usage()) == (at(1), at(11), 2)


def test_a_line_without_usage_repairs_a_cursor_that_is_behind(transcripts: Transcripts) -> None:
    transcripts.say(said("m1", 5, 1))
    transcripts.log(10)
    transcripts.log(20, saved=False)
    transcripts.say(BAD)
    assert transcripts.log(30) is None
    transcripts.agent("a", "auditor", said("s1", 3, 2))
    assert window(transcripts.usage()) == (at(5), at(5), 0, 2)


# The cursor file.

def test_the_cursor_is_written_through_a_rename_in_the_sessions_folder(
        transcripts: Transcripts, monkeypatch: pytest.MonkeyPatch) -> None:
    transcripts.say(said("m1", 1, 1))
    renames, replace = [], session_usage.os.replace
    monkeypatch.setattr(session_usage.os, "replace", lambda *paths: (renames.append(paths), replace(*paths)))
    assert not transcripts.folder.exists()

    transcripts.log(10)

    [(temporary, target)] = renames
    assert (Path(temporary).parent, Path(target)) == (transcripts.folder, transcripts.cursor)
    assert [path.name for path in transcripts.folder.iterdir()] == ["resistance-engine-usage.json"]


def test_a_failed_cursor_write_reaches_the_caller_and_leaves_the_old_cursor(
        transcripts: Transcripts, monkeypatch: pytest.MonkeyPatch) -> None:
    transcripts.say(said("m1", 1, 1))
    transcripts.log(10)
    before = transcripts.cursor.read_text(encoding="utf-8")
    transcripts.say(said("m2", 11, 2))

    def refuse(*_: object) -> None:
        raise PermissionError("no")

    monkeypatch.setattr(session_usage.os, "replace", refuse)
    with pytest.raises(PermissionError):
        transcripts.log(20)
    assert transcripts.cursor.read_text(encoding="utf-8") == before
    assert [path.name for path in transcripts.folder.iterdir()] == ["resistance-engine-usage.json"]


def test_the_cursor_holds_no_text_from_the_transcript(transcripts: Transcripts) -> None:  # R7
    transcripts.say(said("m1", 1, 1), "{" + MARKER)
    transcripts.log(10)
    assert MARKER not in transcripts.cursor.read_text(encoding="utf-8")
