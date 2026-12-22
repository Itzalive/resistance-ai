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


def read() -> session_usage.Reading:
    session, warning = session_usage.find_session()
    assert warning is None
    return session_usage.read_usage(session)


def usage() -> dict:
    """The usage of a reading with nothing to warn about."""
    found, warnings = read()[:2]
    assert warnings == []
    return found


def test_usage_has_exactly_the_stored_shape(transcripts: Transcripts) -> None:
    transcripts.say(message("m1", 1, (10, 20, 30, 40)), message("m2", 2, (1, 1, 1, 1)),
                    message("m3", 3, (5, 6, 7, 8), "claude-other"))
    transcripts.agent("a", "resistance-engine:auditor", message("s1", 4, (100, 200, 300, 400), "claude-sub"))

    assert usage() == {
        "session": SHORT_HASH, "from": None, "through": at(4),
        "main": {MODEL: counts(11, 21, 31, 41), "claude-other": counts(5, 6, 7, 8)},
        "subagents": [{"agent_type": "resistance-engine:auditor",
                       "models": {"claude-sub": counts(100, 200, 300, 400)}}],  # not meta.json's alias
    }


def test_a_message_split_over_lines_counts_once(transcripts: Transcripts) -> None:  # AC2
    transcripts.say(*[message("m1", second, (10, 20, 30, 40)) for second in (1, 2, 3)])
    found = usage()
    assert found["main"] == {MODEL: counts(10, 20, 30, 40)}
    assert found["through"] == at(1)  # a message's time is its first line's


@pytest.mark.parametrize("copied_at", [1, 5], ids=["at its parent's time", "later"])
def test_a_forks_copy_stays_the_main_threads(transcripts: Transcripts, copied_at: int) -> None:  # AC11, AC21
    transcripts.say(message("m1", 1, (10, 20, 30, 40)))
    transcripts.agent("fork", "fork", message("m1", copied_at, (10, 20, 30, 40)), message("s1", 6, (1, 2, 3, 4)))
    found = usage()
    assert found["main"] == {MODEL: counts(10, 20, 30, 40)}
    assert found["subagents"] == [{"agent_type": "fork", "models": {MODEL: counts(1, 2, 3, 4)}}]


def test_a_copy_belongs_to_the_transcript_it_is_earliest_in(transcripts: Transcripts) -> None:
    transcripts.agent("a-fork", "copier", message("s1", 5))
    transcripts.agent("b-parent", "parent", message("s1", 4))
    assert [agent["agent_type"] for agent in usage()["subagents"]] == ["parent"]


def test_each_subagent_is_listed_in_a_stable_order(transcripts: Transcripts) -> None:
    transcripts.say(message("m1", 1))
    transcripts.agent("a", "reviewer", message("s1", 9, (9, 0, 0, 0)))
    transcripts.agent("b", "reviewer", message("s2", 2, (2, 0, 0, 0)))
    transcripts.agent("c", "auditor", message("s3", 10, (10, 0, 0, 0)))
    assert [(agent["agent_type"], agent["models"][MODEL]["input"]) for agent in usage()["subagents"]] == [
        ("auditor", 10), ("reviewer", 2), ("reviewer", 9)]


def test_another_sessions_history_is_not_counted(transcripts: Transcripts) -> None:  # R3
    transcripts.say(message("old", 1, sessionId="another"), message("m1", 2, (1, 2, 3, 4)))
    assert usage()["main"] == {MODEL: counts(1, 2, 3, 4)}


def test_claude_codes_own_notices_are_not_messages(transcripts: Transcripts) -> None:  # R16
    transcripts.say(message("m1", 1), message("n1", 2, (0, 0, 0, 0), "<synthetic>"))
    found = usage()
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
    "timestamp with no offset": message("bad", 2, timestamp="2026-12-22T10:00:02"),
    "no session": without("sessionId"),
}


@pytest.mark.parametrize("line", MALFORMED.values(), ids=MALFORMED)
def test_a_malformed_line_is_skipped_and_counted(transcripts: Transcripts, line: object) -> None:  # AC7, AC18
    transcripts.say(message("m1", 1, (1, 2, 3, 4)), line, message("m2", 3, (1, 2, 3, 4)))
    reading = read()
    assert reading.usage["main"] == {MODEL: counts(2, 4, 6, 8)}
    assert reading.warnings == ["review-log: 1 transcript line can't be read; usage leaves them out"]


def test_a_line_that_is_not_an_assistant_message_is_ignored(transcripts: Transcripts) -> None:
    transcripts.say({"type": "user", "message": {"content": MARKER}}, {"type": "cost-state", "cost": 1}, "[]", "",
                    message("m1", 1))
    assert usage()["main"] == {MODEL: counts(1, 2, 3, 4)}


def test_a_transcript_with_no_message_gives_no_usage(transcripts: Transcripts) -> None:  # AC18
    transcripts.say({"type": "user"}, message("n1", 1, model="<synthetic>"))
    assert read()[:2] == (None, ["review-log: the transcript has no message that can be read; the line has no usage"])


def test_a_transcript_with_only_malformed_messages_gives_no_usage(transcripts: Transcripts) -> None:
    transcripts.say(without("message.usage"), without("message.id"))
    assert read()[:2] == (None, ["review-log: the transcript has no message that can be read "
                                 "(2 transcript lines can't be read); the line has no usage"])


def test_nothing_else_leaves_the_transcript(transcripts: Transcripts) -> None:  # AC6
    line = message("m1", 1, cwd=f"/home/{MARKER}")
    line["message"]["content"].append({"type": "tool_use", "input": {"command": MARKER}})
    line["message"]["usage"][MARKER] = 5
    transcripts.say(line, {"type": "cost-state", "total_cost_usd": 1.5, "note": MARKER}, "{" + MARKER)
    transcripts.agent(MARKER, "auditor", message("s1", 2))
    reading = read()
    text = json.dumps([reading.usage, reading.warnings])
    assert MARKER not in text and SID not in text
    assert set(reading.usage) == {"session", "from", "through", "main", "subagents"}
    assert set(reading.usage["subagents"][0]) == {"agent_type", "models"}
    assert set(reading.usage["main"][MODEL]) == {"input", "output", "cache_read", "cache_write"}


@pytest.mark.parametrize("agent_type", [None, 7, "", "x" * 101, "two\nlines"],
                         ids=["no meta.json", "number", "empty", "too long", "two lines"])
def test_a_subagent_with_no_usable_type_is_unknown(transcripts: Transcripts, agent_type: object) -> None:  # R13
    transcripts.agent("a", agent_type, message("s1", 1))
    assert [agent["agent_type"] for agent in usage()["subagents"]] == ["unknown"]


@pytest.mark.parametrize("meta", ["{", "[]"])
def test_a_subagent_with_a_damaged_meta_file_is_unknown(transcripts: Transcripts, meta: str) -> None:
    transcripts.agent("a", "auditor", message("s1", 1))
    (transcripts.folder / "subagents" / "agent-a.meta.json").write_text(meta, encoding="utf-8")
    assert [agent["agent_type"] for agent in usage()["subagents"]] == ["unknown"]


def test_a_label_of_100_characters_is_kept(transcripts: Transcripts) -> None:
    transcripts.say(message("m1", 1, model="m" * 100))
    transcripts.agent("a", "a" * 100, message("s1", 1))
    found = usage()
    assert list(found["main"]) == ["m" * 100]
    assert found["subagents"][0]["agent_type"] == "a" * 100


def test_a_transcript_that_cannot_be_opened_gives_no_partial_count(transcripts: Transcripts) -> None:
    transcripts.say(message("m1", 1))
    (transcripts.folder / "subagents" / "agent-a.jsonl").mkdir(parents=True)
    with pytest.raises(OSError):
        read()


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
