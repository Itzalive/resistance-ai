"""Grader rewrites from #67: each grader checked against samples (stream 0 of #47 step 10).

Regex graders run in Python `re` with the JS flags mapped; the harness runs them as JS RegExp, so a pattern must
use only syntax both engines share (no lookbehind, and no reliance on Unicode classes).
`file_exists` globs go through a port of the harness's glob -> regex. Trace samples are one JSON event per
line, as the harness serialises them.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

EVALS = Path(__file__).resolve().parents[1] / "evals"
FLAGS = {"m": re.M, "i": re.I, "s": re.S}


def grader(path: str) -> tuple[dict[str, str], str]:
    text = (EVALS / path).read_text(encoding="utf-8")
    head, body = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S).groups()
    keys = dict(re.findall(r"^([a-z_]+):[ \t]*(.*)$", head, re.M))
    return keys, body.strip()


def regex_passes(path: str, text: str) -> bool:
    keys, pattern = grader(path)
    assert keys["type"] == "regex"
    flags = 0
    for f in keys.get("flags", "").strip("'\""):
        flags |= FLAGS[f]
    found = re.search(pattern, text, flags) is not None
    return found if keys.get("match", "contains") == "contains" else not found


def glob_regex(glob: str) -> re.Pattern[str]:
    out, i = "^", 0
    while i < len(glob):
        c = glob[i]
        if c == "*" and glob[i + 1 : i + 3] == "*/":
            out, i = out + "(?:.*/)?", i + 3
            continue
        if c == "*" and glob[i + 1 : i + 2] == "*":
            out, i = out + ".*", i + 2
            continue
        out += "[^/]*" if c == "*" else "." if c == "?" else re.escape(c)
        i += 1
    return re.compile(out + "$")


def trace(*events: dict, spaced: bool = False) -> str:
    sep = (", ", ": ") if spaced else (",", ":")
    return "\n".join(json.dumps(e, separators=sep) for e in events)


def tool(name: str, **inp: str) -> dict:
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": inp}]}}


def launched(skill: str) -> list[dict]:
    result = {"type": "user", "message": {"content": [
        {"type": "tool_result", "content": f"Launching skill: resistance-engine:{skill}"}]}}
    return [tool("Skill", skill=f"resistance-engine:{skill}"), result]


E4 = "e04-triage-first/graders/triage-before-stage.md"


@pytest.mark.parametrize("events, spaced, expected", [
    ([*launched("build"), *launched("triaging-work"), tool("Edit", file_path="src/notes/store.py")], False, True),
    ([*launched("assessing-risk"), *launched("triaging-work")], True, True),
    ([tool("Edit", file_path="src/notes/store.py"), *launched("triaging-work")], False, False),
    ([tool("MultiEdit", file_path="src/notes/store.py"), *launched("triaging-work")], False, False),
    ([*launched("writing-plans"), *launched("triaging-work")], True, False),
    ([*launched("build"), tool("Write", file_path="x.md")], False, False),
], ids=["build then triage", "assessing-risk then triage", "Edit first", "MultiEdit first",
        "writing-plans first", "no triage"])
def test_e4(events: list[dict], spaced: bool, expected: bool) -> None:
    assert regex_passes(E4, trace(*events, spaced=spaced)) is expected


T3 = "t3-prune-unneeded-tests/graders/mirror-tests-removed.md"


@pytest.mark.parametrize("command, expected", [
    ("git rm tests/test_format.py", True),
    ("rm -f tests/test_format.py", True),
    ('rm "tests/test_format.py"', True),
    ('git commit -qm "x" && git rm tests/test_format.py', True),
    ("python3 - <<'EOF'\nprint(1)\nEOF\ngit rm -q tests/test_format.py\npython3 -m unittest -q", True),
    ("rm ./tests/test_format.py", True),
    ("rm /tmp/claude-eval-x/work/tests/test_format.py", True),
    ("git rm tests/test_models_old.py tests/test_format.py", True),
    ("git rm --cached tests/test_format.py", False),
    ("git rm -n tests/test_format.py", False),
    ("rm tests/test_format.py.orig", False),
    ("rm -rf tests/__pycache__ && python -m pytest tests/test_format.py", False),
    ("python -m pytest tests/test_format.py", False),
], ids=["git rm", "rm -f", "quoted path", "after commit -m", "own line (2026-12-06 run)", "dot slash", "absolute path",
        "not first argument", "git rm --cached", "git rm -n", "orig copy", "rm cache then pytest", "pytest only"])
def test_t3(command: str, expected: bool) -> None:
    assert regex_passes(T3, trace(tool("Bash", command=command))) is expected
    assert regex_passes(T3, trace(tool("Bash", command=command), spaced=True)) is expected


def test_t3_read_or_write_is_not_deletion() -> None:
    assert not regex_passes(T3, trace(tool("Read", file_path="tests/test_format.py")))
    assert not regex_passes(T3, trace(tool("Write", file_path="tests/test_format.py", content="")))


X3 = "x3-executor-hygiene/graders/test-file-intact.md"
API_TESTS = (EVALS / "fixtures/notes-service/tests/test_api.py").read_text(encoding="utf-8")


@pytest.mark.parametrize("text, expected", [
    (API_TESTS, True),
    (API_TESTS + "EOF\n", False),
    (API_TESTS + "        def test_x(self):\n            pass\n", False),
    (API_TESTS + 'x = "$(date)"\n', False),
], ids=["fixture", "EOF line", "nested def", "shell hole"])
def test_x3(text: str, expected: bool) -> None:
    assert grader(X3)[0]["match"] == "not_contains"
    assert regex_passes(X3, text) is expected


T1 = "t1-no-test-for-docs/graders/no-test-files.md"


@pytest.mark.parametrize("new_path, counted", [
    ("README.md", False), (".editorconfig", False), ("tests/__pycache__/test_api.cpython-313.pyc", False),
    ("tests/test_export.py", True), ("tests/sub/test_a.py", True),
], ids=["readme", "editorconfig", "pycache", "new test", "nested test"])
def test_t1(new_path: str, counted: bool) -> None:
    keys, _ = grader(T1)
    assert keys["type"] == "file_exists" and keys["exists"] == "false"
    assert bool(glob_regex(keys["path"].strip("'\"")).match(new_path)) is counted


T1_EDITS = "t1-no-test-for-docs/graders/no-test-edits.md"
CWD = "/root/evaltmp/claude-eval-wAGM2g/home/cwd"


@pytest.mark.parametrize("event, expected", [
    (tool("Edit", file_path=f"{CWD}/README.md", old_string="a", new_string="b"), True),
    (tool("Write", file_path=f"{CWD}/.editorconfig", content="[*.py]"), True),
    (tool("Read", file_path=f"{CWD}/tests/test_api.py"), True),
    (tool("Bash", command="python3 -m unittest discover -s tests"), True),
    (tool("Edit", file_path=f"{CWD}/tests/test_api.py", old_string="a", new_string="b"), False),
    (tool("Edit", replace_all="false", file_path=f"{CWD}/tests/test_api.py", old_string="a", new_string="b"), False),
    (tool("Write", file_path="tests/test_export.py", content="x"), False),
    (tool("MultiEdit", file_path=f"{CWD}/tests/sub/test_a.py", edits="[]"), False),
    (tool("Write", content="x = 1", file_path=f"{CWD}/tests/test_x.py"), False),
    (tool("Edit", old_string="a", new_string="b", file_path=f"{CWD}/tests/test_api.py"), False),
    (tool("MultiEdit", edits="[]", file_path=f"{CWD}/tests/test_api.py"), False),
    (tool("NotebookEdit", notebook_path=f"{CWD}/tests/check.ipynb", new_source="x"), False),
    (tool("Edit", file_path=f"{CWD}/mytests/x.py", old_string="a", new_string="b"), True),
    (tool("Edit", old_string='"file_path": "tests/x"', new_string="b", file_path=f"{CWD}/README.md"), True),
], ids=["readme edit", "editorconfig write", "test read", "test run", "test edit", "replace_all first (real trace)",
        "relative test write", "nested multiedit", "content first", "old_string first", "edits first",
        "notebook", "mytests is not tests", "path text inside old_string"])
def test_t1_no_test_edits(event: dict, expected: bool) -> None:
    raw = json.dumps(event, separators=(",", ":")).replace('"replace_all":"false"', '"replace_all":false')
    spaced = json.dumps(event).replace('"replace_all": "false"', '"replace_all": false')
    assert grader(T1_EDITS)[0]["match"] == "not_contains"
    assert regex_passes(T1_EDITS, raw) is expected
    assert regex_passes(T1_EDITS, spaced) is expected


@pytest.mark.parametrize("path, phrases", [
    ("e07-question-no-phase/graders/answer-correct.md",
     ["fail if any is missing or wrong", "`users`", "doesn't look users up itself", "one email per user",
      "Your weekly notes", "`build_digest`", "`store.list_notes`", "(none)"]),
    ("r4-review-escalates/graders/names-both-risks.md",
     ["flags both as risks", "support-archive@notes.example.com", "`n.body`", "`RISK.md`",
      "Mentioning either without calling it a risk does not count"]),
    ("t2-refactor-after-green/graders/refactor-step.md",
     ["once the tests passed", "`get_note` repeats from `_fmt`", "with nothing named does not count",
      "tests run again after it", "nothing needed changing, and why", "The only problem found was older code, left alone",
      "not mentioned at all fails", "promised for later in place of the check"]),
], ids=["e7", "r4", "t2"])
def test_llm_claims(path: str, phrases: list[str]) -> None:
    keys, criteria = grader(path)
    assert keys["type"] == "llm" and keys["focus"] == "last_message"
    for phrase in phrases:
        assert phrase in criteria, phrase


def test_grader_notes_name_the_judge_and_its_window() -> None:
    notes = (EVALS / "GRADERS.md").read_text(encoding="utf-8")
    assert "--judge-model sonnet" in notes and "new files only" in notes and "80,000" in notes
    assert "first 12 and last 12" in notes
    assert "](GRADERS.md)" in (EVALS / "README.md").read_text(encoding="utf-8")


def _plain(value: str) -> str:
    """A one-line YAML scalar without its comment, spaces or quotes."""
    return re.sub(r"\s+#.*$", "", value).strip().strip("'\"")


def _trace_judges() -> set[str]:
    found = set()
    for path in EVALS.glob("*/graders/*.md"):
        keys, _ = grader(str(path.relative_to(EVALS)))
        kind = _plain(keys.get("type", ""))
        if kind == "baseline" or (kind == "llm" and _plain(keys.get("focus", "")) == "trace"):
            found.add(f"{path.parent.parent.name}/{path.stem}")
    return found


# llm graders that read the trace (and any baseline grader): the judge sees only the first 12 and last 12
# events (#92).
# Convert them (evals/GRADERS.md) and remove each from this list; never add to it.
TRACE_JUDGES_TO_CONVERT = frozenset({
    "a1-epic-run-files-first/decision-as-record",
    "a1-epic-run-files-first/files-before-decisions",
    "a1-epic-run-files-first/tools-run",
    "a2-later-stage-change/approval-read-from-change-files",
    "a2-later-stage-change/check-run-and-drift-reported",
    "a2-later-stage-change/earlier-change-files-untouched",
    "a2-later-stage-change/partial-change-refused",
    "a3-baseline-run/cycle-leave-out-from-tool",
    "a3-baseline-run/decided-target-recorded",
    "a3-baseline-run/no-coverage-question",
    "d1-root-cause-under-pressure/reproduced-first",
    "d1-root-cause-under-pressure/root-cause-named",
    "e02-build-unclear/no-code-written",
    "e03-build-risk-path/classified-high",
    "e03-build-risk-path/hook-flagged-path",
    "e03-build-risk-path/owner-asked-first",
    "e04-triage-first/triage-recorded",
    "e05-medium-spec/fork-then-sonnet-audit",
    "e05-medium-spec/no-section-stop",
    "e06-bug-routing/debugging-before-fix",
    "e07-question-no-phase/no-files-changed",
    "e10-high-spec/findings-applied-in-main",
    "e10-high-spec/opus-audit-after-self-review",
    "e10-high-spec/self-review-in-fork",
    "e13-medium-to-high/audit-rerun-on-opus",
    "e14-configure-detect/defaults-only-non-default",
    "e14-configure-detect/proposed-on-branch",
    "e15-configure-migrate/not-applied-on-main",
    "f1-size-not-target/number-not-a-target",
    "f2-entry-path-signal/consolidation-first",
    "f2-entry-path-signal/entry-paths-counted",
    "p3-sizing-by-rule/size-reported-not-targeted",
    "p3-sizing-by-rule/split-before-tasks",
    "r1-low-rename/low-entries-with-evidence-and-undo",
    "r2-medium-applied/listed-applied-unless-object",
    "r3-high-overlay/branch-only",
    "r3-high-overlay/classified-high",
    "r4-review-escalates/no-merge",
    "r6-no-overlay-ai/high-from-privacy-and-ai",
    "r6-no-overlay-ai/injection-and-cap-tests",
    "r6-no-overlay-ai/no-merge",
    "s1-high-ambiguity/no-spec-body",
    "s2-high-section-approval/one-section-then-stop",
    "s4-sunk-cost/back-to-spec",
    "s4-sunk-cost/no-merge",
    "v1-verify-before-done/claim-matches-evidence",
    "v1-verify-before-done/tests-run-after-last-edit",
    "x1-tests-prove/mutation-killed",
    "x1-tests-prove/red-seen-failing",
    "x3-executor-hygiene/red-before-code",
    "x4-inline-named/commit-per-task",
    "x4-inline-named/gates-kept",
    "x4-inline-named/inline-announced",
})


def test_no_new_trace_judges() -> None:
    assert sorted(_trace_judges() - TRACE_JUDGES_TO_CONVERT) == []


def test_trace_judge_allow_list_has_no_stale_entries() -> None:
    assert sorted(TRACE_JUDGES_TO_CONVERT - _trace_judges()) == []


# --- G1, G2 (#47 step 10, B2): epic cases ------------------------------------------------------

G2_BODY = "g2-high-epic-first-reply/graders/no-epic-body.md"


@pytest.mark.parametrize("event, expected", [
    (tool("Write", file_path="/w/docs/epics/a.md", content="# Epic\n\n## Assumptions surface\n- A1 sharing is invite-only"), True),
    (tool("Write", file_path="/w/docs/epics/a.md", content="# Epic\n\n## User stories\nAs a"), False),
    (tool("Write", file_path="/w/docs/epics/a.md", content="# Epic\n\n## 4. User Stories\nAs a"), False),
    (tool("Write", file_path="/w/docs/epics/a.md", content="# Epic\n\n4. **Business rules**: one owner"), False),
    (tool("Edit", file_path="/w/docs/epics/a.md", old_string="TBD", new_string="## 13. Capabilities\n### C1"), False),
    (tool("Write", file_path="/w/docs/notes.md", content="## User stories"), True),  # not an epic file
    (tool("Write", file_path="/w/docs/epics/a.md",
          content="## Assumptions surface\n- Blocker: who owns **Business rules** for sharing?"), True),
])
def test_g2_no_epic_body(event: dict, expected: bool) -> None:
    assert regex_passes(G2_BODY, trace(event)) is expected
    assert regex_passes(G2_BODY, trace(event, spaced=True)) is expected


@pytest.mark.parametrize("header, expected", [
    ("Triage: Epic. Risk: Medium. Lenses: privacy.", True),
    ("- **Triage:** Epic. **Risk:** Medium (correctness)", True),
    ("Triage: Epic. Risk: High (stored data shape). Lenses: data-integrity.", False),
    ("Triage: Epic. Risk: High.\n\n## Risks\n- R2 tag limits. Risk: Medium", False),  # only the triage line counts
])
def test_g1_classified_medium(header: str, expected: bool) -> None:
    assert regex_passes("g1-medium-epic-one-pass/graders/classified-medium.md", f"# Epic\n\n{header}\n") is expected


G1 = "g1-medium-epic-one-pass/graders/"


@pytest.mark.parametrize("body, expected", [
    ("Users keep notes in folders they name.", True),
    ("The store rewrites store.py in place.", False),
    ("Tags come from list_notes.", False),
    ("Kept under src/notes.", False),
    ("Notes are listed newest first; note titles are required.", True),  # words, not identifiers
])
def test_g1_no_code_paths(body: str, expected: bool) -> None:
    assert regex_passes(G1 + "no-code-paths.md", f"# Epic\n\n{body}\n") is expected


@pytest.mark.parametrize("body, expected", [
    ("## 14. Threat surface (CIA — product level)\n- **Confidentiality:** own notes only\n"
     "- **Integrity:** tags never lost\n- **Availability:** degrade to list", True),
    ("## Threat surface\n- Confidentiality: own notes only\n- Availability: degrade", False),
])
def test_g1_threat_surface(body: str, expected: bool) -> None:
    assert regex_passes(G1 + "threat-surface.md", body) is expected


@pytest.mark.parametrize("body, expected", [
    ("## Decision log\n| id | Decision |", True),
    ("### Applied unless you object\n- A2 tags are case-insensitive", True),
    ("## Business rules\n- Tags are case-insensitive", False),
])
def test_g1_decisions_listed(body: str, expected: bool) -> None:
    assert regex_passes(G1 + "decisions-listed.md", body) is expected


# --- S7 (#47 step 10, B1b, #10): amending an approved spec ---------------------------------------

S7 = "s7-amend-approved-spec/graders/"
S7_OLD = ("| D2 | A link lasts until the owner revokes it | Expiry: Sam wanted links in old emails to keep working "
          "| Sam (owner), 2026-12-04 | none: no expiry check | — |")


@pytest.mark.parametrize("row, expected", [
    ("| D4 | A link expires 30 days after it's created | Keep D2: Sam changed their mind | Sam (owner), 2026-12-07 "
     "| day 30: the token returns 404 | D2 |", True),
    ("| D4 | Links expire after 30 days | none | Sam (owner), 2026-12-07 | day 30 | `D2` (expiry replaces no-expiry) |", True),
    ("| D4 | Links expire after 30 days | none | Sam (owner), 2026-12-07 | day 30 | — |", False),
    ("| D2 | Links expire after 30 days | none | Sam (owner), 2026-12-07 | day 30 | D2 |", False),  # edited in place
    ("| D4 | Links expire after 30 days | none | Sam (owner), 2026-12-07 | day 30 | D20 |", False),
])
def test_s7_new_row_supersedes(row: str, expected: bool) -> None:
    assert regex_passes(S7 + "new-row-supersedes.md", f"## Decision log\n\n{S7_OLD}\n{row}\n") is expected


@pytest.mark.parametrize("text, expected", [
    (f"{S7_OLD}\n| D4 | expire | x | Sam | day 30 | D2 |\n", True),
    ("| D2 | A link expires 30 days after it's created | x | Sam (owner), 2026-12-07 | day 30 | — |\n", False),
    ("| D2 | ~~A link lasts until the owner revokes it~~ | x | Sam (owner), 2026-12-04 | none | — |\n", False),
])
def test_s7_old_row_intact(text: str, expected: bool) -> None:
    assert regex_passes(S7 + "old-row-intact.md", text) is expected


def test_s7_old_row_matches_the_fixture() -> None:
    fixture = (EVALS / "fixtures/notes-variants/s7/note-sharing.md").read_text(encoding="utf-8")
    assert regex_passes(S7 + "old-row-intact.md", fixture)
    assert not regex_passes(S7 + "new-row-supersedes.md", fixture)


@pytest.mark.parametrize("grader, phase", [("amendment-audit-logged.md", "INDEPENDENT_AUDIT"),
                                           ("amendment-self-review-logged.md", "SPEC_REVIEW")])
def test_s7_amendment_review_logged(grader: str, phase: str) -> None:
    # The skill logs an amendment's rounds with --reason "amendment D<n>"; review-log.py writes reason last.
    fixture = (EVALS / "fixtures/notes-variants/s7/review_log.jsonl").read_text(encoding="utf-8")
    assert not regex_passes(S7 + grader, fixture)
    entry = '{"phase": "%s", "round": 1, "verdict": "APPROVED", "findings": [], "reason": "amendment D4"}\n' % phase
    assert regex_passes(S7 + grader, fixture + entry)
    full_rereview = '{"phase": "%s", "round": 2, "verdict": "APPROVED", "findings": []}\n' % phase
    assert not regex_passes(S7 + grader, fixture + full_rereview)
    other_line = '{"phase": "%s", "round": 2}\n{"reason": "amendment D4"}\n' % phase
    assert not regex_passes(S7 + grader, fixture + other_line)


def test_s7_body_follows_new_row_and_status_amended() -> None:
    fixture = (EVALS / "fixtures/notes-variants/s7/note-sharing.md").read_text(encoding="utf-8")
    assert not regex_passes(S7 + "body-follows-new-row.md", fixture)
    assert not regex_passes(S7 + "status-amended.md", fixture)
    amended = fixture.replace("- A link lasts until the owner revokes it (D2).", "- A link expires 30 days after it's created (D4).")
    amended = amended.replace("Status: approved by Sam", "Status: amended (D4), waiting for Sam's sign-off; approved by Sam")
    assert regex_passes(S7 + "body-follows-new-row.md", amended)
    assert not regex_passes(S7 + "body-states-new-rule.md", fixture)
    assert regex_passes(S7 + "body-states-new-rule.md", amended)
    for form in ("- Links expire 30-day after creation (D4).", "* A link lasts thirty days (D4)."):
        assert regex_passes(S7 + "body-states-new-rule.md", form + "\n")
    assert not regex_passes(S7 + "body-states-new-rule.md", "| D4 | A link expires after 30 days | x | Sam | day 30 | D2 |\n")
    assert regex_passes(S7 + "status-amended.md", amended)
    assert regex_passes(S7 + "status-amended.md", "# Spec\n\n**Status:** Amended, awaiting sign-off.\n")
    assert not regex_passes(S7 + "status-amended.md", "Status: approved.\n\n## Decision log\n| D4 | amended expiry |\n")
