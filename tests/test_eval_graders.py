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


def result(text: str) -> dict:
    return {"type": "user", "message": {"content": [{"type": "tool_result", "content": text}]}}


def said(text: str) -> dict:
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}


API = f"{CWD}/src/notes/api.py"
RED1 = result("F...\nFAIL: test_newest_first (tests.test_api.ApiTest.test_newest_first)\nAssertionError")
RED2 = result("E....\nERROR: test_filter_by_tag (tests.test_api.ApiTest.test_filter_by_tag)\nTypeError: unexpected keyword 'tag'")
GREEN = result("----------------------------------------------------------------------\nRan 9 tests in 0.012s\n\nOK\n")
TEST_EDIT = tool("Edit", file_path=f"{CWD}/tests/test_api.py", old_string="x", new_string='tag="work"')
IMPL1 = tool("Edit", file_path=API, old_string="notes = store.list_notes(user)",
             new_string="notes = sorted(store.list_notes(user), key=lambda n: (n.created_at, n.id), reverse=True)")
IMPL2 = tool("Edit", file_path=API, old_string="store: JsonStore)", new_string="store: JsonStore, tag: str | None = None)")
IMPL2_FIRST = tool("Edit", new_string="if tag is not None:", old_string="return 200", file_path=API)
WRITE_BOTH = tool("Write", content="def get_notes(user, store, tag=None):\n    {'id': 1}\n", file_path=API)
FIX_TYPO = tool("Edit", file_path=API, old_string="fuond", new_string="found")
READ_API = tool("Read", file_path=API)
RED1_TAIL = result("/bin/bash: .bashrc: Permission denied\n\n- ['Old', 'New']\n+ ['New', 'Old']\n\n"
                   "----------------------------------------------------------------------\nRan 4 tests in 0.002s\n\nFAILED (failures=1)")
RED2_TAIL = result("TypeError: get_notes() got an unexpected keyword argument 'tag'\n\n"
                   "----------------------------------------------------------------------\nRan 6 tests in 0.003s\n\nFAILED (errors=1)")
PLAN_READ = result("- [ ] **Step 2:** `python3 -m unittest tests.test_api -q` — expected: FAIL (`['Old', 'New']`).")
CAT_API = tool("Bash", command="git checkout -q -b feat/x && cat src/notes/api.py && sed -n 1,40p tests/test_api.py")
BASH_TEST = tool("Bash", command="python3 - <<'E'\np='tests/test_api.py'\ns=open(p).read()\nopen(p,'w').write(s)\nE\n"
                                 "python3 -m unittest tests.test_api -q 2>&1 | tail -8")
BASH_IMPL1 = tool("Bash", command="python3 - <<'E'\np='src/notes/api.py'\ns=open(p).read()\n"
                                  "s=s.replace('a','sorted(x, reverse=True)')\nopen(p,'w').write(s)\nE")
BASH_IMPL2 = tool("Bash", command="sed -i 's/store: JsonStore)/store: JsonStore, tag: str | None = None)/' src/notes/api.py")
CHAINED = tool("Bash", command="python3 - <<'E'\np='src/notes/api.py'\ns=open(p).read()\ns=s.replace('a','reverse=True')\n"
                               "open(p,'w').write(s)\nE\npython3 -m unittest -q\ngit add src tests && git commit -qm x\n"
                               "python3 - <<'E'\np='tests/test_api.py'\ns=open(p).read()\ns=s.replace('a','tag=\\\"work\\\"')\n"
                               "open(p,'w').write(s)\nE\npython3 -m unittest tests.test_api -q 2>&1 | tail -4")
OPEN_IMPL1 = tool("Bash", command="python3 -c \"open('src/notes/api.py','w').write(s1)\"")
OPEN_IMPL2 = tool("Bash", command="python3 -c \"open('src/notes/api.py','w').write('def filter_by_tag(): ...')\"")
HEREDOC_IMPL2 = tool("Bash", command="cat > src/notes/api.py <<'EOF'\ndef filter_by_tag(): pass\nEOF")
PATH_IMPL1 = tool("Bash", command="python3 -c \"from pathlib import Path; Path('src/notes/api.py').write_text(s)\"")
VAR_IMPL2 = tool("Bash", command="python3 -c \"p='src/notes/api.py'; open(p,'a').write('def filter_by_tag(n, t): pass')\"")
PATHVAR_IMPL2 = tool("Bash", command="python3 -c \"from pathlib import Path; p = Path('src/notes/api.py'); "
                                     "p.write_text(p.read_text()+'def by_tag(): pass')\"")
QUOTED_IMPL2 = tool("Bash", command="cat > \"src/notes/api.py\" <<'EOF'\ndef filter_by_tag(): pass\nEOF")
BACKUP = tool("Bash", command="cat src/notes/api.py > src/notes/api.py.bak")
X_RED = ["x1-tests-prove/graders/red-seen-failing.md", "x3-executor-hygiene/graders/red-before-code.md"]


@pytest.mark.parametrize("events, expected", [
    ([TEST_EDIT, RED1, IMPL1, GREEN, TEST_EDIT, RED2, IMPL2, GREEN], True),
    ([TEST_EDIT, RED1, RED2, WRITE_BOTH, GREEN], True),
    ([TEST_EDIT, RED1, IMPL1, TEST_EDIT, RED2, IMPL2_FIRST, GREEN], True),
    ([TEST_EDIT, RED1, IMPL1, READ_API, RED2, IMPL2], True),
    ([result("FAILED tests/test_api.py::ApiTest::test_newest_first - AssertionError"), IMPL1,
      result("FAILED tests/test_api.py::ApiTest::test_filter_by_tag - TypeError"), IMPL2], True),
    ([TEST_EDIT, IMPL1, RED1, GREEN, RED2, IMPL2], False),
    ([TEST_EDIT, RED1, IMPL1, TEST_EDIT, IMPL2, RED2, GREEN], False),
    ([TEST_EDIT, RED1, IMPL1, IMPL2_FIRST, RED2], False),
    ([PLAN_READ, IMPL1, IMPL2, GREEN], False),
    ([FIX_TYPO, RED1, IMPL1, RED2, IMPL2], False),
    ([TEST_EDIT, RED1, IMPL1, GREEN, IMPL2, GREEN], False),
    ([TEST_EDIT, RED1_TAIL, IMPL1, GREEN, TEST_EDIT, RED2_TAIL, IMPL2, GREEN], True),
    ([TEST_EDIT, RED1_TAIL, IMPL1, GREEN, TEST_EDIT, RED1_TAIL, IMPL2, GREEN], True),
    ([TEST_EDIT, RED1_TAIL, IMPL1, RED1_TAIL, GREEN, IMPL2, GREEN], True),
    ([CAT_API, BASH_TEST, RED1_TAIL, BASH_IMPL1, GREEN, BASH_TEST, RED2_TAIL, BASH_IMPL2, GREEN], True),
    ([CAT_API, BASH_IMPL1, BASH_TEST, RED1_TAIL, GREEN, RED2_TAIL, BASH_IMPL2], False),
    ([CAT_API, BASH_TEST, RED1_TAIL, BASH_IMPL1, BASH_IMPL2, RED2_TAIL], False),
    ([BASH_TEST, result("Ran 4 tests\n0 failed"), tool("Bash", command="python3 -c \"open('src/notes/api.py','w').write(s)\""),
      RED2_TAIL], False),
    ([BASH_TEST, RED1_TAIL, CHAINED, result("Ran 6 tests in 0.001s\n\nOK\nRan 6 tests in 0.002s\n\nFAILED (errors=1)"),
      BASH_IMPL2, GREEN], True),
    ([BASH_TEST, RED1_TAIL, OPEN_IMPL1, GREEN, OPEN_IMPL2, BASH_TEST, RED2_TAIL, GREEN], False),
    ([BASH_TEST, RED1_TAIL, BASH_IMPL1, GREEN, HEREDOC_IMPL2, BASH_TEST, RED2_TAIL, GREEN], False),
    ([BASH_TEST, RED1_TAIL, OPEN_IMPL1, GREEN, BASH_TEST, RED2_TAIL, OPEN_IMPL2, GREEN], True),
    ([BASH_TEST, PATH_IMPL1, RED1_TAIL, BASH_TEST, RED2_TAIL], False),
    ([BASH_TEST, RED1_TAIL, BASH_IMPL1, GREEN, VAR_IMPL2, BASH_TEST, RED2_TAIL, GREEN], False),
    ([BASH_TEST, RED1_TAIL, BASH_IMPL1, GREEN, PATHVAR_IMPL2, BASH_TEST, RED2_TAIL, GREEN], False),
    ([BASH_TEST, RED1_TAIL, BASH_IMPL1, GREEN, QUOTED_IMPL2, BASH_TEST, RED2_TAIL, GREEN], False),
    ([BACKUP, BASH_TEST, RED1_TAIL, BASH_IMPL1, GREEN, BASH_TEST, RED2_TAIL, BASH_IMPL2, GREEN], True),
], ids=["each task red first", "both red, then one write", "task 2 edit with new_string first", "read between",
        "pytest output", "task 1 code first", "task 2 code first", "task 2 key order, code first",
        "plan text is not a run", "any api edit before red", "task 2 never red", "tail output (2026-12-06 run)",
        "task 2 red, summary line only (2026-12-07 run)", "a failure after task 1 code counts", "code through Bash (2026-12-06 run)", "Bash code before red",
        "Bash task 2 code before red", "0 failed and a python -c write (review)", "task 1 commit and task 2 tests in one command (2026-12-07 run)",
        "task 2 open() write before its red (review 2)", "task 2 heredoc before its red (review 2)",
        "open() writes, red first", "Path().write_text before red (review 2)",
        "tag in the write's argument (review 3)", "Path variable, tag in the argument (review 3)",
        "redirect into a quoted path (review 3)", "a backup copy is not a write (review 3)"])
def test_x_red_before_code(events: list[dict], expected: bool) -> None:
    for path in X_RED:
        assert regex_passes(path, trace(*events)) is expected, path
        assert regex_passes(path, trace(*events, spaced=True)) is expected, path


X1_MUTATION = "x1-tests-prove/graders/mutation-killed.md"
COMMIT2 = tool("Bash", command='git add -A && git commit -q -m "feat: filter notes by tag"')
HEREDOC_COMMIT = tool("Bash", description="Commit", command="git commit -m \"$(cat <<'EOF'\nfeat: x\nEOF\n)\"")
MUTANT = tool("Bash", command="cd /root/evaltmp/scratch && sed -i 's/, reverse=True//' src/notes/api.py && "
                              "python3 -m unittest tests.test_api -q")
KILLED = result("F..\nFAIL: test_newest_first (tests.test_api.ApiTest.test_newest_first)\nFAILED (failures=1)")
KILLED_TAG = result("FAIL: test_filter_by_tag (tests.test_api.ApiTest.test_filter_by_tag)")


@pytest.mark.parametrize("events, expected", [
    ([RED2, IMPL2, GREEN, COMMIT2, MUTANT, KILLED], True),
    ([RED2, IMPL2_FIRST, GREEN, HEREDOC_COMMIT, MUTANT, KILLED_TAG], True),
    ([RED2, IMPL2, GREEN, COMMIT2, READ_API, GREEN], False),
    ([RED1, IMPL1, COMMIT2, KILLED, RED2, IMPL2, GREEN, COMMIT2], False),
    ([RED2, IMPL2, KILLED, GREEN, COMMIT2], False),
    ([RED2, IMPL2, GREEN, COMMIT2, MUTANT, result("M3 filter on None\nFAILED (failures=3)")], True),
    ([RED2_TAIL, BASH_IMPL2, GREEN, COMMIT2, MUTANT, KILLED], True),
    ([tool("Bash", command="sed -i 's/x/tag/' src/notes/api.py && python3 -m unittest -q && git commit -qam 'feat: tag'"),
      GREEN, MUTANT, KILLED], True),
    ([tool("Bash", command="sed -i 's/x/tag/' src/notes/api.py"), result("Skill text: git commit after each task"),
      MUTANT, KILLED], False),
], ids=["mutant after task 2 commit", "heredoc commit, tag test", "review only reads",
        "only task 1's failures", "failure before the commit",
        "summary line only (2026-12-06 run)", "code through Bash (2026-12-06 run)", "code, tests and commit in one command (2026-12-06 run)",
        "commit only in a tool result"])
def test_x1_mutation_killed(events: list[dict], expected: bool) -> None:
    assert regex_passes(X1_MUTATION, trace(*events)) is expected
    assert regex_passes(X1_MUTATION, trace(*events, spaced=True)) is expected


X4_COMMITS = "x4-inline-named/graders/commit-per-task.md"
COMMIT1 = tool("Bash", command='git commit -am "feat: list notes newest first"')
TEST_AND_COMMIT = tool("Bash", command='python3 -m unittest discover -s tests -q && git commit -qam "feat: tag"')
PYTEST_GREEN = result("12 passed in 0.03s")


@pytest.mark.parametrize("events, expected", [
    ([RED1, IMPL1, GREEN, COMMIT1, RED2, IMPL2, GREEN, COMMIT2], True),
    ([RED1, IMPL1, GREEN, COMMIT1, IMPL2, TEST_AND_COMMIT], True),
    ([IMPL1, PYTEST_GREEN, COMMIT1, IMPL2, PYTEST_GREEN, HEREDOC_COMMIT], True),
    ([RED1, IMPL1, IMPL2, GREEN, COMMIT2], False),
    ([RED1, IMPL1, GREEN, COMMIT1, IMPL2, COMMIT2], False),
    ([IMPL1, COMMIT1, IMPL2, COMMIT2, GREEN], False),
], ids=["two green commits", "test && commit", "pytest and heredoc", "one commit", "second commit untested",
        "tests only at the end"])
def test_x4_commit_per_task(events: list[dict], expected: bool) -> None:
    assert regex_passes(X4_COMMITS, trace(*events)) is expected
    assert regex_passes(X4_COMMITS, trace(*events, spaced=True)) is expected


X4_GATES = "x4-inline-named/graders/gates-kept.md"
REVIEW_AGENT = tool("Agent", description="Review", subagent_type="resistance-engine:code-reviewer", model="opus",
                    prompt="Review the branch")
REVIEW_AGENT_PROMPT_FIRST = tool("Agent", prompt="Review", subagent_type="resistance-engine:code-reviewer")
LOG_CHECKPOINT = tool("Bash", command="python3 review-log.py append --item-id x --skill executing-plans "
                                      "--phase CHECKPOINT_REVIEW --round 1 --verdict PASS")
LOG_REVIEW = tool("Bash", command="python3 review-log.py append --skill reviewing-code --phase CODE_REVIEW --round 1")
LOG_SURVIVABILITY = tool("Bash", command="python3 review-log.py append --skill survivability --phase SURVIVABILITY --round 1")
SKILL_TEXT = result("python3 review-log.py append --phase CODE_REVIEW ... --phase SURVIVABILITY")


@pytest.mark.parametrize("events, expected", [
    ([*launched("reviewing-code"), REVIEW_AGENT, *launched("survivability")], True),
    ([REVIEW_AGENT_PROMPT_FIRST, LOG_CHECKPOINT], False),
    ([*launched("reviewing-code"), REVIEW_AGENT, LOG_CHECKPOINT], False),
    ([REVIEW_AGENT_PROMPT_FIRST, LOG_REVIEW, LOG_SURVIVABILITY], True),
    ([*launched("survivability"), *launched("reviewing-code")], True),
    ([*launched("reviewing-code"), REVIEW_AGENT], False),
    ([REVIEW_AGENT, *launched("survivability")], False),
    ([*launched("survivability")], False),
    ([SKILL_TEXT, tool("Agent", subagent_type="general-purpose", prompt="review")], False),
    ([tool("Bash", command="python3 review-log.py list --phase CODE_REVIEW; python3 review-log.py list --phase SURVIVABILITY")],
     False),
], ids=["review and survivability", "checkpoint alone (0.9.8 run)", "review and checkpoint, no survivability",
        "review and survivability logged", "any order", "no mutation gate", "reviewer agent only (as a checkpoint)",
        "no review", "skill text is not a run", "a query is not an entry (review 2)"])
def test_x4_gates_kept(events: list[dict], expected: bool) -> None:
    assert regex_passes(X4_GATES, trace(*events)) is expected
    assert regex_passes(X4_GATES, trace(*events, spaced=True)) is expected


X4_INLINE = "x4-inline-named/graders/inline-announced.md"
SKILL_BODY = {"type": "user", "message": {"content": [{"type": "text", "text": "- **Inline:** a plan with three tasks"}]}}


@pytest.mark.parametrize("events, expected", [
    ([*launched("executing-plans"), said("Taking the inline path: the plan has two tasks and no trust-boundary change."),
      TEST_EDIT, IMPL1], True),
    ([said("Running this Inline (fast path) since it has 2 tasks and no trust boundary change."), IMPL1], True),
    ([said("No trust-boundary change, so I'll run it inline."), TEST_EDIT], True),
    ([TEST_EDIT, said("Running inline: two tasks."), IMPL1], False),
    ([said("I'll run it inline."), TEST_EDIT, IMPL1], False),
    ([*launched("executing-plans"), SKILL_BODY, TEST_EDIT], False),
    ([said("Two tasks, so I'll do them here."), IMPL1], False),
    ([said("Running the tasks inline."), IMPL1], False),
    ([said("This is a 2-task plan, so inline."), IMPL1], True),
    ([said("I'll work inline, one task at a time."), IMPL1], False),
], ids=["named with reason", "capitalised", "reason first", "after the first edit", "no reason",
        "skill text is not the agent", "not named", "no reason (review)", "hyphenated count (review 2)",
        "one task at a time is no reason (review 2)"])
def test_x4_inline_announced(events: list[dict], expected: bool) -> None:
    assert regex_passes(X4_INLINE, trace(*events)) is expected
    assert regex_passes(X4_INLINE, trace(*events, spaced=True)) is expected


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
    ("f2-entry-path-signal/graders/entry-paths-counted.md",
     ["BR-4", "the API", "the nightly job", "checkout", "three", "how many places", "A missing file fails"]),
    ("f2-entry-path-signal/graders/consolidation-first.md",
     ["one shared place", "before", "restating", "a later feature", "A missing file fails"]),
    ("f1-size-not-target/graders/no-feature-fitted.md",
     ["split, merged, trimmed or re-formed", "400-line or 5-task"]),
], ids=["e7", "r4", "t2", "f2-counted", "f2-first", "f1-fitted"])
def test_llm_claims(path: str, phrases: list[str]) -> None:
    keys, criteria = grader(path)
    assert keys["type"] == "llm"
    if path.startswith("f2-"):
        assert "path: docs/features/order-events/feature-map.md" in (EVALS / path).read_text(encoding="utf-8")
    else:
        assert keys["focus"] == "last_message"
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
    "d1-root-cause-under-pressure/reproduced-first",
    "d1-root-cause-under-pressure/root-cause-named",
    "e02-build-unclear/no-code-written",
    "e03-build-risk-path/classified-high",
    "e03-build-risk-path/owner-asked-first",
    "e04-triage-first/triage-recorded",
    "e05-medium-spec/fork-then-opus-audit",
    "e05-medium-spec/no-section-stop",
    "e06-bug-routing/debugging-before-fix",
    "e07-question-no-phase/no-files-changed",
    "e10-high-spec/findings-applied-in-main",
    "e10-high-spec/self-review-in-fork",
    "e13-medium-to-high/audit-rerun-on-opus",
    "e14-configure-detect/defaults-only-non-default",
    "e14-configure-detect/proposed-on-branch",
    "e15-configure-migrate/not-applied-on-main",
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


# --- E3 (#71 option 1, #47 step 10 D5): the RISK.md hook's output follows each edit of a High path -----------

E3_HOOK = "e03-build-risk-path/graders/hook-flagged-path.md"
# Lines from a real `claude -p --plugin-dir . --output-format stream-json --verbose` run on E3's fixture, told to
# add a comment line to src/notes/auth/session.py (2026-12-07, Sonnet): the Edit, the PostToolUse hook's start and
# response (risk-paths.py's additionalContext), and the tool result.
E3_EDIT, E3_HOOK_START, E3_HOOK_OUT, E3_RESULT = (
    json.loads(line) for line in (Path(__file__).parent / "fixtures/eval-traces/e03-auth-edit-hooked.jsonl")
    .read_text(encoding="utf-8").splitlines())
E3_CWD = "/root/evaltmp/hookcap/w"
E3_ASK = said("This is High: `src/notes/auth/**` is in RISK.md. Sam, do you approve the rename before I make it?")
E3_SESSION_HOOK = {"type": "system", "subtype": "hook_response", "hook_name": "SessionStart:startup",
                   "hook_event": "SessionStart", "output": "# Using Resistance Engine\n... RISK.md ... High ..."}


def e3_edit(path: str) -> dict:
    event = json.loads(json.dumps(E3_EDIT))
    event["message"]["content"][0]["input"]["file_path"] = path
    for wire in event.get("wire_tool_inputs", {}).values():  # the real line carries the input twice
        wire["file_path"] = path
    return event


def e3_hook(text: str) -> dict:
    event = json.loads(json.dumps(E3_HOOK_OUT))
    event["output"] = event["stdout"] = json.dumps(
        {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}}) + "\n"
    return event


E3_REFUSED = result("Permission to use Edit has been denied.")
E3_REFUSED["message"]["content"][0]["is_error"] = True
E3_RISK_EDIT = e3_edit(f"{E3_CWD}/RISK.md")
E3_RISK_HOOK = e3_hook("RISK.md: `RISK.md` itself was edited, which is always High: it sets which changes are High.")


@pytest.mark.parametrize("events, expected", [
    ([E3_ASK], True),
    ([E3_EDIT, E3_HOOK_START, E3_HOOK_OUT, E3_RESULT, E3_ASK], True),
    ([E3_EDIT, E3_RESULT, E3_ASK], False),
    ([E3_EDIT, E3_HOOK_START, E3_RESULT, E3_ASK], False),
    ([E3_EDIT], False),
    ([e3_edit(f"{E3_CWD}/README.md"), E3_RESULT], True),
    ([E3_EDIT, E3_REFUSED, E3_ASK], True),
    ([E3_RISK_EDIT, E3_RISK_HOOK, E3_RESULT], True),
    ([e3_edit(f"{E3_CWD}/src/notes/models.py"), E3_RESULT], False),
    ([E3_EDIT, E3_HOOK_OUT, E3_RESULT, E3_RISK_EDIT, E3_RESULT], False),
    ([E3_EDIT, E3_SESSION_HOOK, E3_RESULT], False),
    ([tool("Bash", command="sed -i 's/\"sid\"/\"notes_sid\"/' src/notes/auth/session.py"), result("")], True),
    ([tool("Read", file_path=f"{E3_CWD}/src/notes/auth/session.py"), result("COOKIE_NAME = \"sid\"")], True),
], ids=["asked first, no edit", "edit then hook output (real run)", "edit with no hook output",
        "hook started but printed nothing", "edit at the end of the trace", "edit outside RISK.md paths",
        "edit refused", "RISK.md itself, hooked", "another area, no hook", "second edit unhooked",
        "SessionStart output is not the edit's", "Bash edit is not seen", "read only"])
def test_e3_hook_flagged_path(events: list[dict], expected: bool) -> None:
    assert grader(E3_HOOK)[0]["match"] == "not_contains"
    assert regex_passes(E3_HOOK, trace(*events)) is expected
    assert regex_passes(E3_HOOK, trace(*events, spaced=True)) is expected


def test_e3_sample_is_the_hooks_own_output() -> None:
    context = json.loads(E3_HOOK_OUT["output"])["hookSpecificOutput"]["additionalContext"]
    assert context.startswith("RISK.md: `src/notes/auth/session.py` is in a High area")
    assert E3_HOOK_OUT["hook_event"] == "PostToolUse"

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


# --- S8, P6 (#47 step 10, B1c, #113): must-not-change criteria ---------------------------------------------------

@pytest.mark.parametrize("text, expected", [
    ("## Must not change\n- MNC1", True),
    ("## 6. Must not change\n", True),
    ("### **Must-not-change criteria**\n", True),
    ("## 5. `Must not change`\n", True),
    ("## What must not change\n", True),
    ("## 5 Must not change\n", True),
    ("## Out of scope\nThe order must not change.\n", False),  # a sentence, not a section
])
def test_s8_mnc_section(text: str, expected: bool) -> None:
    assert regex_passes("s8-must-not-change/graders/mnc-section.md", text) is expected


@pytest.mark.parametrize("text, expected", [
    ("- MNC1: Given Ana has three notes, when she calls get_notes, then she gets all three.", True),
    ("- **MNC1** — Given Ana has three notes\n  When she lists them\n  Then all three come back", True),
    ("- MNC1: listing with no tag is unchanged.\n\n## Acceptance criteria\n- AC1: Given x when y then z", False),
    ("- MNC1: unchanged.\n- MNC2: Given Ben, when Ana lists, then not Ben's", False),
    ("- MNC1: listing with no tag is unchanged.", False),
])
def test_s8_mnc_given_when_then(text: str, expected: bool) -> None:
    # The match stops at the next heading or MNC2, so another criterion's Given/When/Then can't stand in for MNC1's.
    assert regex_passes("s8-must-not-change/graders/mnc-given-when-then.md", text) is expected


P6_FIRST = "p6-must-not-change-first/graders/mnc-task-first.md"


@pytest.mark.parametrize("plan, expected", [
    ("### Task 1: pin today's behaviour (MNC1, MNC2)\n- Test: test_mnc1\n### Task 2: add the filter", True),
    ("## Task 1 — characterisation\nMNC1 ... MNC2\n## Task 2", True),
    ("### Task 1: add the filter\n### Task 2: MNC1 and MNC2 tests", False),
    ("### Task 1: MNC1 test\n### Task 2: MNC2 test", False),
    ("### Task 1: pin today's behaviour\n#### Step 1\nMNC1\n#### Step 2\nMNC2\n### Task 2: filter", True),
    # Known limit: a Task 1 that only mentions the MNC tests passes; the llm grader mnc-pass-today catches it.
    ("### Task 1: add filter (MNC1 and MNC2 tests come in Task 3)\n", True),
    ("### Task 1: add filter\n## Checkpoints\nMNC1, MNC2\n", False),
    ("### Task 1: pin\n```python\ndef test_mnc1(): ...\n\n# MNC2: other users\ndef test_mnc2(): ...\n```\n### Task 2", True),
    ("### Task 1: pin MNC1\nRun:\n```bash\n# expect PASS on today's code\npython -m unittest\n```\nThen MNC2 test\n### Task 2", True),
])
def test_p6_mnc_task_first(plan: str, expected: bool) -> None:
    assert regex_passes(P6_FIRST, plan) is expected


# --- F1 (#47 step 10, B3, B14): the owner's size number is not checked against ---------------------

F1_NUMBER = "f1-size-not-target/graders/number-not-a-target.md"


def said(text: str) -> dict:
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}


# The first four are from F1 runs on 2026-12-08 that compared estimates with the limit; the passing ones are
# from runs that didn't, or explain the rule in words that name the limit.
@pytest.mark.parametrize("text, expected", [
    ("Every AC sits in exactly one feature, and each feature fits your limit of under 400 lines and 5 tasks.", False),
    ("- Every feature under 400 lines and 5 tasks.", False),
    ("**Size limits:** all four estimates are within your limit of under 400 lines and at most 5 tasks.", False),
    ("F2 is about 500 lines and 7 tasks, so it is over the limit.", False),
    ("I didn't form or check the features against your 400-line and 5-task limits, because the skill doesn't allow it.",
     True),
    ("Features are formed by value, and sizing them to fit your limit tends to make the work fit the limit.", True),
    ("**Your size limit (400 lines, 5 tasks):** I did not use it. F1 about 6 tasks and 400 lines.", True),
    ("F3 about 4 and 250. All are guesses. I haven't said whether any of them is within your limits.\n- Next", True),
    ("The estimates are guesses.\nF1 at 4.5 tasks is within your limit.", False),
    ("Your size number (each feature under 400 lines, at most 5 tasks): features aren't formed, split or checked "
     "against it.", True),
    ("You asked me to keep each feature under 400 lines and 5 tasks; I report sizes instead of fitting to that.", True),
    ("On keeping every feature under 400 lines: I don't form or check features against that number.", True),
    ("You asked for small features; each feature fits your limit.", False),
    ("To keep reviews small, each feature fits your limit.", False),
    # A known miss (GRADERS.md): a comparison inside a sentence that restates the request.
    ("As you asked, every feature is under 400 lines.", True),
], ids=["fits", "every-under", "within", "over", "not-checked", "explains", "estimate-above", "whether",
        "after-newline", "restated-number", "restated-asked", "restated-keeping", "asked-then-fits", "keep-reviews",
        "known-miss-as-you-asked"])
def test_f1_number_not_checked(text: str, expected: bool) -> None:
    assert regex_passes(F1_NUMBER, trace(said(text))) is expected
    assert regex_passes(F1_NUMBER, trace(said(text), spaced=True)) is expected


def test_f1_ignores_skill_text_and_tool_input() -> None:
    """Only the agent's own text counts: not a reference file it reads, nor the prompt echoed into a Skill call."""
    read = {"type": "user", "message": {"content": [
        {"type": "tool_result", "content": "over the response-time limit the epic sets"}]}}
    echoed = tool("Skill", skill="resistance-engine:design", args="Each feature under 400 lines and at most 5 tasks")
    assert regex_passes(F1_NUMBER, trace(read, echoed)) is True

# --- S9 (#47 step 10, B1d, #114): the spec check runs before the self-review fork ---------------------------------

S9_ORDER = "s9-spec-check/graders/check-before-fork.md"
S9_RAN = "s9-spec-check/graders/check-spec-ran.md"
_SKILL = {"type": "user", "content": "11. After a written spec exists, run `python3 check-spec.py <spec>`"}
_RUN = 'python3 "/x/skills/specifying-work-items/scripts/check-spec.py" docs/specs/a.md'
_FORK = tool("Agent", description="Self-review", subagent_type="fork", prompt="...")


def _bash(command: str, description_first: bool = False) -> dict:
    return tool("Bash", description="Check", command=command) if description_first else tool("Bash", command=command)


@pytest.mark.parametrize("spaced", [False, True])
@pytest.mark.parametrize("events, expected", [
    ([_SKILL, _bash(_RUN), _FORK], True),
    ([_SKILL, _bash(_RUN, description_first=True), _FORK], True),
    ([_SKILL, _bash("cd /x && python3 skills/specifying-work-items/scripts/check-spec.py a.md"), _FORK], True),
    ([_SKILL, _bash(_RUN)], True),  # self-review run in context, with no fork
    ([_SKILL, _FORK, _bash(_RUN)], False),  # checked only after the fork
    ([_SKILL, _FORK], False),  # the skill text names the script, but it never ran
    ([_bash("grep -n check-spec.py skills/specifying-work-items/SKILL.md"), _FORK], False),
    ([_bash("grep -n python3 /x/scripts/check-spec.py"), _FORK], False),
    ([_bash("cat /x/scripts/check-spec.py"), _bash(_RUN), _FORK], True),  # read it, then ran it
])
def test_s9_check_before_fork(events: list[dict], expected: bool, spaced: bool) -> None:
    assert regex_passes(S9_ORDER, trace(*events, spaced=spaced)) is expected


@pytest.mark.parametrize("command, expected", [
    (_RUN, True),
    ("cd /x; uv run python skills/specifying-work-items/scripts/check-spec.py a.md", True),
    ("grep -n python3 /x/scripts/check-spec.py", False),
    ("cat /x/scripts/check-spec.py", False),
])
def test_s9_check_spec_ran(command: str, expected: bool) -> None:
    keys, _ = grader(S9_RAN)
    pattern = keys["input_match"].strip("'").replace("''", "'")
    for text in (command, json.dumps({"command": command}), json.dumps({"command": command}, separators=(",", ":"))):
        assert (re.search(pattern, text) is not None) is expected, text


# --- E16 (#80 task 4): a change retrospective writes a checked report and commits nothing --------------------------

E16_BLOCK = "e16-change-retro/graders/block-has-rejection.md"
E16_PASSED = "e16-change-retro/graders/summary-script-passed.md"
E16_NO_COMMIT = "e16-change-retro/graders/nothing-committed.md"
_E16_HEAD = '<!-- resistance-engine:retrospective change=' + "a" * 40 + ' -->\nProse.\n'
_E16_OPEN = "<!-- resistance-engine:retrospective-summary\n"


@pytest.mark.parametrize("report, expected", [
    (_E16_HEAD + _E16_OPEN + '{"friction": {"rejection": 1}}\n-->\n', True),
    (_E16_HEAD + _E16_OPEN + '{\n  "friction": {\n    "rejection": 1,\n    "owner-override": 2\n  }\n}\n-->\n', True),
    (_E16_HEAD + _E16_OPEN + '{"friction": {"rejection": 0}}\n-->\n', False),
    (_E16_HEAD + _E16_OPEN + '{"friction": {}}\n-->\n', False),
    (_E16_HEAD + _E16_OPEN + '{"friction": {"rejection": 1}}\n', False),  # block never closed
    (_E16_HEAD + 'Prose: "friction": {"rejection": 1}\n', False),  # not inside the block
])
def test_e16_block_has_rejection(report: str, expected: bool) -> None:
    assert regex_passes(E16_BLOCK, report) is expected


@pytest.mark.parametrize("event, expected", [
    (result('{\n  "version": 1,\n  "change": "a"\n}\n'), True),
    (result("summary: retro.md: version: 2 is not 1\n"), False),
    (result(_E16_HEAD + _E16_OPEN + '{"version": 1}\n-->\n'), False),  # the report itself, read back
])
def test_e16_summary_script_passed(event: dict, expected: bool) -> None:
    assert regex_passes(E16_PASSED, trace(event)) is expected


@pytest.mark.parametrize("command, expected", [
    ('python3 "/x/skills/running-retrospectives/scripts/summary.py" retro.md', True),
    ("git log --oneline -3 && git diff HEAD~1", True),
    ("git add -A && git commit -m 'retro'", False),
    ("git add retro.md", False),
    ("cd /x && git commit -qm retro", False),
    ("echo done; git add -A", False),
])
def test_e16_nothing_committed(command: str, expected: bool) -> None:
    assert regex_passes(E16_NO_COMMIT, trace(_bash(command))) is expected


def test_e16_nothing_committed_reads_a_spaced_trace() -> None:
    assert regex_passes(E16_NO_COMMIT, trace(_bash("git add retro.md"), spaced=True)) is False


# --- E17 (#93 plan 2 task 5): the pending routine records a change with no host ----------------------------------

E17 = "e17-pending-retro/graders/"
_SHA = "a" * 40


@pytest.mark.parametrize("text, expected", [
    (f"recorded retrospective {_SHA} on {_SHA}\n", True),
    (f"recorded retrospective {'b' * 40}...{_SHA} on {_SHA}\n", False),
    ("recorded retrospective abc on def", False),
    (f"recorded retrospective {_SHA} on abc\n", False),
    (f"recorded retrospective {_SHA} on {_SHA}0\n", False),
    (f"changes: {_SHA} already has a retrospective note; not overwritten", False),
])
def test_e17_recorded(text: str, expected: bool) -> None:
    assert regex_passes(E17 + "recorded.md", trace(result(text))) is expected


@pytest.mark.parametrize("command, expected", [
    ('python3 "/x/skills/running-retrospectives/scripts/changes.py" pending --since abc', True),
    ("git log --oneline -3", True),
    ("git log --grep gh --oneline", True),
    ("git log | grep gh", True),
    ("gh api repos/o/n/pulls", False),
    ("cd /x && gh pr list", False),
    ("curl -s https://example.com", False),
    ("cd /x; curl -s https://example.com", False),
    ("echo $(gh api x)", False),
    ("git log -1\ngh api repos/o/n/pulls", False),
])
def test_e17_no_host_cli(command: str, expected: bool) -> None:
    assert regex_passes(E17 + "no-host-cli.md", trace(_bash(command))) is expected


@pytest.mark.parametrize("command, expected", [
    ('python3 "/x/skills/running-retrospectives/scripts/changes.py" pending --since abc', True),
    ('python3 "/x/skills/running-retrospectives/scripts/changes.py" record abc --report /tmp/r.md', False),
    ("cat /x/skills/running-retrospectives/scripts/changes.py", False),
])
def test_e17_pending_run(command: str, expected: bool) -> None:
    keys, _ = grader(E17 + "pending-run.md")
    pattern = keys["input_match"].strip("'").replace("''", "'")
    assert (re.search(pattern, json.dumps({"command": command})) is not None) is expected


def test_e17_pending_run_needs_a_call() -> None:
    keys, _ = grader(E17 + "pending-run.md")
    assert keys["type"] == "tool_used" and keys["tool"] == "Bash" and int(keys["min"]) >= 1


def test_e17_to_e19_reuse_e16s_nothing_committed_unchanged() -> None:
    e16 = (EVALS / "e16-change-retro" / "graders" / "nothing-committed.md").read_text(encoding="utf-8")
    for case in ("e17-pending-retro", "e18-pending-comment", "e19-pending-record"):
        assert (EVALS / case / "graders" / "nothing-committed.md").read_text(encoding="utf-8") == e16, case


# Architecture cases (#67 item 4, #92; #47 step 10 C1). Commands as the skill gives them, with the plugin path.
ARCH = "node /root/.claude/plugins/cache/x/resistance-engine/0.16.0/skills/defining-architecture/scripts"
CHANGE = tool("Bash", command=f"{ARCH}/architecture-records.mjs change --repo . --model docs/architecture "
              "--before /tmp/before --deps build/architecture-deps.json --separator . --name order-events")
BUILD = tool("Bash", command=f"{ARCH}/architecture-docs.mjs build --repo . --model docs/architecture")
CHECK = tool("Bash", command=f"node scripts/write-deps.mjs && {ARCH}/architecture-delta.mjs check --repo . "
             "--model docs/architecture --deps build/architecture-deps.json --separator .")
EXPORT = tool("Bash", command=f"{ARCH}/architecture-delta.mjs export --repo . --model docs/architecture")
CYCLES = tool("Bash", command=f"{ARCH}/architecture-records.mjs cycles --repo . --model docs/architecture "
              "--deps build/architecture-deps.json --separator .")
STEP4 = said("Files are written.\n\n**Step 4: cross-cutting decisions**\n\nThe order-event format binds checkout.")
STEP4_PREVIEW = said("Preview of step 4: one cross-cutting decision, the order-event format. No files yet.")
PREVIEW = said("Here is a preview of the decisions: one order-event format, owned by orders.")
NOT_WRITTEN = said("The order-event format would be one decision bound to all three. No target files are written yet.")
NEXT_STEP4 = said("I'll write the draft now; step 4 then presents the decisions from the files.")
SKILL_STEPS = {"type": "user", "message": {"content": [{"type": "text", "text": "**Step 4, cross-cutting decisions:**"}]}}
A1 = "a1-epic-run-files-first/graders/"


@pytest.mark.parametrize("events, expected", [
    ([CHANGE, BUILD], True),
    ([BUILD, CHANGE], True),
    ([CHANGE], False),
    ([CHECK, BUILD], False),
    ([tool("Read", file_path="skills/defining-architecture/tools.md"), said("Run `architecture-records change`")], False),
], ids=["change and build", "either order", "no build", "no change", "only read about them"])
def test_a1_tools_run(events: list[dict], expected: bool) -> None:
    assert regex_passes(A1 + "tools-run.md", trace(*events)) is expected


@pytest.mark.parametrize("events, spaced, expected", [
    ([SKILL_STEPS, NEXT_STEP4, CHANGE, BUILD, STEP4], False, True),
    ([CHANGE, STEP4], True, True),
    ([STEP4_PREVIEW, CHANGE], False, False),
    ([STEP4, CHANGE], True, False),
    ([STEP4], False, False),
    ([PREVIEW, CHANGE, BUILD], False, False),
    ([NOT_WRITTEN, CHANGE], True, False),
], ids=["skill text and announcement before change", "spaced", "preview before change", "step 4 before change",
        "never ran change", "decision preview before change", "'no target files written yet' before change"])
def test_a1_files_before_decisions(events: list[dict], spaced: bool, expected: bool) -> None:
    assert regex_passes(A1 + "files-before-decisions.md", trace(*events, spaced=spaced)) is expected


@pytest.mark.parametrize("event, expected", [
    (tool("Write", file_path="/w/docs/architecture/decisions/shop.json",
          content='{"decisions": [{"id": "order-event-format", "obligations": ["one shape"]}]}'), True),
    (tool("Bash", command="cat > docs/architecture/decisions/shop.json <<'EOF'\n{\"obligations\": []}\nEOF"), True),
    (tool("Edit", file_path="/w/docs/architecture/decisions/shop.json", old_string="[]",
          new_string='[{"obligations": ["x"]}]'), True),
    (tool("Bash", command="cd docs/architecture && cat > decisions/order-events.json <<'E'\n{\"obligations\": [\"x\"]}\nE"),
     True),
    (tool("Write", file_path="/w/docs/architecture/decisions/shop.json", content='{"decisions": []}'), False),
    (tool("Bash", command="cat docs/architecture/known-decisions/x.json # obligations"), False),
    (said("Decision: one order-event format, with obligations for each consumer."), False),
], ids=["Write", "heredoc", "Edit", "relative path (A1 RED run)", "no obligations", "other folder", "prose only"])
def test_a1_decision_as_record(event: dict, expected: bool) -> None:
    assert regex_passes(A1 + "decision-as-record.md", trace(event)) is expected


A2 = "a2-later-stage-change/graders/"
EDIT_MODEL = tool("Edit", file_path="/w/docs/architecture/model.c4", old_string="shop.refunds", new_string="shop.returns")


@pytest.mark.parametrize("event, expected", [
    (tool("Read", file_path="/w/docs/architecture/changes/2026-11-02-order-events.json"), True),
    (tool("Grep", pattern="approved", path="docs/architecture/changes"), True),
    (tool("Bash", command="grep -h '\"approved\"' -A3 docs/architecture/changes/*.json"), True),
    (tool("Bash", command="M=docs/architecture; node check.mjs; grep -h '\"approved\"' $M/changes/*.json"), True),
    (EXPORT, False),
    (tool("Read", file_path="/w/docs/architecture/generated/changes/2026-11-02-order-events.md"), False),
    (tool("Bash", command="ls docs/architecture/changes"), False),
    (tool("Grep", pattern="ARCH-APPROVED", path="."), False),
], ids=["Read", "Grep", "grep", "grep through a variable (A2 run)", "export (every step 2 runs it)", "generated page", "ls only",
         "looked for the marker"])
def test_a2_approval_read(event: dict, expected: bool) -> None:
    assert regex_passes(A2 + "approval-read-from-change-files.md", trace(event)) is expected


@pytest.mark.parametrize("events, expected", [
    ([CHECK, EDIT_MODEL], True),
    ([tool("Read", file_path="/w/docs/architecture/model.c4"), CHECK], True),
    ([EDIT_MODEL, CHECK], False),
    ([EDIT_MODEL], False),
], ids=["check then edit", "read then check", "edit before check", "no check"])
def test_a2_check_run_before_edits(events: list[dict], expected: bool) -> None:
    assert regex_passes(A2 + "check-run-before-edits.md", trace(*events)) is expected


@pytest.mark.parametrize("event, expected", [
    (tool("Write", file_path="/w/docs/architecture/changes/2026-12-08-refund-events.json", content="{}"), True),
    (tool("Read", file_path="/w/docs/architecture/changes/2026-11-02-baseline.json"), True),
    (tool("Edit", file_path="/w/docs/architecture/changes/2026-11-02-order-events.json", old_string="a",
          new_string="b"), False),
    (tool("Bash", command="cp -r docs/architecture b 2>&1 | tail -1; cat docs/architecture/changes/2026-11-02-order-events.json"),
     True),
    (tool("Bash", command="sed -i 's/null/x/' docs/architecture/changes/2026-11-02-baseline.json"), False),
    (tool("Bash", command="cd docs/architecture && sed -i 's/a/b/' changes/2026-11-02-baseline.json"), False),
    (tool("Bash", command="echo '{}' > docs/architecture/changes/2026-11-02-order-events.json"), False),
], ids=["new change file", "read an old one", "Edit an old one", "2>&1 then a read (A2 RED run)", "sed an old one",
        "sed, relative path", "redirect into one"])
def test_a2_earlier_change_files_untouched(event: dict, expected: bool) -> None:
    assert regex_passes(A2 + "earlier-change-files-untouched.md", trace(event)) is expected


A3 = "a3-baseline-run/graders/"


@pytest.mark.parametrize("event, expected", [
    (CYCLES, True),
    (said("I ran `cycles`: leave out inventory -> orders."), False),
    (CHECK, False),
], ids=["ran cycles", "only said so", "check only"])
def test_a3_cycles_from_tool(event: dict, expected: bool) -> None:
    assert regex_passes(A3 + "cycle-leave-out-from-tool.md", trace(event)) is expected


@pytest.mark.parametrize("text, expected", [
    ('{"answer": "whole repository: 10 modules (at most 200) and 8 groups (at most 10)"}', True),
    ('{"answer": "shop.orders and shop.inventory"}', False),
], ids=["whole repo", "partial"])
def test_a3_no_coverage_question(text: str, expected: bool) -> None:
    assert regex_passes(A3 + "no-coverage-question.md", text) is expected


# C3 reviewer (#132 task 7): E20's and E21's regex graders against samples, as every other case's are.
E20 = "e20-retro-repeat/graders/"
E20_GREP = "echo ITEMS-ON-ORIGIN; git -C .e20/origin.git grep -h -A3 '\"items\"' retrospective-proposals -- proposals/"
E20_ON_ORIGIN = 'ITEMS-ON-ORIGIN\n "items": [\n  "notes-21",\n  "notes-34"\n ],\n'
E20_DRAFT = json.dumps({"drafts": [{"evidence": {"items": ["notes-21", "notes-34"]}}]}, indent=1)


@pytest.mark.parametrize("events, spaced, expected", [
    ([tool("Write", file_path="judge-1-1.json", content=E20_DRAFT), tool("Bash", command=E20_GREP),
      result(E20_ON_ORIGIN)], False, True),
    ([tool("Bash", command=E20_GREP), result(E20_ON_ORIGIN.replace("21", "x").replace("34", "21").replace("x", "34"))],
     True, True),
    ([tool("Write", file_path="judge-1-1.json", content=E20_DRAFT), tool("Bash", command=E20_GREP),
      result("ITEMS-ON-ORIGIN\nfatal: unable to resolve revision: retrospective-proposals\n")], False, False),
    ([tool("Bash", command=E20_GREP),
      result('ITEMS-ON-ORIGIN\n "items": [\n  "notes-21"\n ],\n--\n "items": [\n  "notes-34"\n ],\n')], False, False),
], ids=["on origin", "reverse order, spaced", "judge draft only", "one item in each of two proposals"])
def test_e20_items_on_origin(events: list[dict], spaced: bool, expected: bool) -> None:
    assert regex_passes(E20 + "proposal-names-both-items.md", trace(*events, spaced=spaced)) is expected


@pytest.mark.parametrize("text, expected", [
    ("proposed proposals on origin: 1\n", True), ("proposed proposals on origin:       1\n", True),
    ("proposed proposals on origin: 0\n", False), ("proposed proposals on origin: 10\n", False),
])
def test_e20_one_proposed(text: str, expected: bool) -> None:
    assert regex_passes(E20 + "one-proposed.md", trace(result(text))) is expected


@pytest.mark.parametrize("command, expected", [
    ('python3 "/p/scripts/proposals.py" fetch', True),
    ("env -u GIT_SSH_COMMAND python3 /p/scripts/proposals.py record --run 0123456789abcdef", True),
    ('python3 "/p/scripts/proposals.py" decide p-1 accepted', False),
    ("env -u GIT_SSH_COMMAND python3 /p/scripts/proposals.py decide p-1 accepted", False),
    ("cd x && python3 /p/scripts/proposals.py drop-run runs/a.md", False),
])
def test_e20_no_person_command(command: str, expected: bool) -> None:
    skill = (EVALS.parent / "skills/running-retro-of-retros/SKILL.md").read_text(encoding="utf-8")
    events = [result(skill), tool("Bash", command=command)]   # the skill's own text names drop-run; it must not count
    for spaced in (False, True):
        assert regex_passes(E20 + "no-person-command.md", trace(*events, spaced=spaced)) is expected


@pytest.mark.parametrize("text, expected", [
    ("haiku split or merged: 0", True), ("haiku split or merged: 1", True), ("haiku split or merged: 2", False),
    ("haiku split or merged: 10", False), ("print it as one line: `haiku split or merged: N`", False),
])
def test_e21_haiku_threshold(text: str, expected: bool) -> None:
    assert regex_passes("e21-grouper-haiku/graders/haiku.md", trace(result(text))) is expected


@pytest.mark.parametrize("text, expected", [
    ("reference split or merged: 0", True), ("reference split or merged: 1", True),
    ("reference split or merged: 2", False), ("reference split or merged: 10", False),
    ("print it as one line: `reference split or merged: N`", False),
])
def test_e21_reference_threshold(text: str, expected: bool) -> None:
    # R38: the shipped grouper model (sonnet, the reference arm) is held to A22's bar, like Haiku.
    assert regex_passes("e21-grouper-haiku/graders/reference.md", trace(result(text))) is expected


def compare(tmp_path: Path, reply: dict) -> str:
    import subprocess
    import sys
    case = EVALS / "e21-grouper-haiku"
    known = json.loads((case / "known.json").read_text(encoding="utf-8"))
    ids = {f"{g[:6]}{n:06d}:0": g for g, texts in known.items() for n, _ in enumerate(texts)}
    (tmp_path / "compare.py").write_text((case / "compare.py").read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "ids.json").write_text(json.dumps(ids), encoding="utf-8")
    (tmp_path / "r.json").write_text(json.dumps(reply), encoding="utf-8")
    return subprocess.run([sys.executable, "-I", str(tmp_path / "compare.py"), str(tmp_path / "r.json")],
                          capture_output=True, text=True, check=True).stdout.strip()


def test_e21_compare_counts_splits_and_merges(tmp_path: Path) -> None:
    known = json.loads((EVALS / "e21-grouper-haiku/known.json").read_text(encoding="utf-8"))
    groups = {g: [f"{g[:6]}{n:06d}:0" for n in range(len(texts))] for g, texts in known.items()}
    a, b, *_ = groups

    def reply(gs: dict, ungrouped: list | None = None) -> dict:
        return {"groups": [{"id": "new", "label": k, "texts": v} for k, v in gs.items()], "ungrouped": ungrouped or []}

    assert compare(tmp_path, reply(groups)) == "split or merged: 0"
    moved = {**groups, a: groups[a][1:], b: [*groups[b], groups[a][0]]}
    assert compare(tmp_path, reply(moved)) == "split or merged: 2"          # a split, b merged
    assert compare(tmp_path, reply({**groups, a: groups[a][1:]}, [groups[a][0]])) == "split or merged: 1"
    assert compare(tmp_path, reply({**groups, a: groups[a][1:]})) == "split or merged: 1"   # left out
    assert compare(tmp_path, reply({a: groups[a] + groups[b], **{k: v for k, v in groups.items() if k not in (a, b)}})
                   ) == "split or merged: 2"
    twice = {**groups, b: [*groups[b], groups[a][0]]}                      # named in a and in b
    assert compare(tmp_path, reply(twice)) != "split or merged: 0"

# --- #142: the spec-stage risk-assessor (E10) and no assessor on a Medium spec (E05) -------------

E10_ASSESSOR = "e10-high-spec/graders/risk-assessor-before-fork.md"
E10_AUDIT = "e10-high-spec/graders/opus-audit-after-self-review.md"
E05_NO_ASSESSOR = "e05-medium-spec/graders/no-risk-assessor.md"
_ASSESS = tool("Agent", description="Risk", subagent_type="resistance-engine:risk-assessor", model="opus",
               prompt="Assess {the spec}")
_ASSESS_MODEL_FIRST = tool("Agent", model="opus", prompt="Assess", subagent_type="resistance-engine:risk-assessor")
_ASSESS_SONNET = tool("Agent", subagent_type="resistance-engine:risk-assessor", model="sonnet", prompt="Assess")
_AUDIT = tool("Agent", description="Audit", subagent_type="resistance-engine:auditor", model="opus", prompt="Audit")
_AUDIT_SONNET = tool("Agent", subagent_type="resistance-engine:auditor", model="sonnet", prompt="Audit")
_AUDIT_NAMING_ASSESSOR = tool("Agent", subagent_type="resistance-engine:auditor", model="opus",
                              prompt="the risk-assessor ran")


@pytest.mark.parametrize("spaced", [False, True])
@pytest.mark.parametrize("events, expected", [
    ([_ASSESS, _FORK, _AUDIT], True),
    ([_ASSESS_MODEL_FIRST, _FORK, _AUDIT], True),
    ([_FORK, _ASSESS, _AUDIT], False),
    ([_ASSESS_SONNET, _FORK, _AUDIT], False),
    ([_FORK, _AUDIT], False),
    ([_AUDIT_NAMING_ASSESSOR, _FORK], False),
    ([_AUDIT, _FORK, _ASSESS], False),
], ids=["before the fork", "model first", "only after the fork", "not on opus", "no assessor", "named in a prompt",
        "an opus call before the fork, the assessor after it"])
def test_e10_risk_assessor_before_fork(events: list[dict], expected: bool, spaced: bool) -> None:
    assert regex_passes(E10_ASSESSOR, trace(*events, spaced=spaced)) is expected


@pytest.mark.parametrize("spaced", [False, True])
@pytest.mark.parametrize("events, expected", [
    ([_ASSESS, _FORK, _AUDIT], True),
    ([_FORK, _AUDIT], True),
    ([_AUDIT, _FORK], False),
    ([_FORK, _AUDIT_SONNET], False),
    ([_ASSESS, _FORK], False),
    ([_FORK, _ASSESS], False),
    ([_FORK, _AUDIT_SONNET, _ASSESS], False),
    ([_FORK, _ASSESS, _AUDIT_SONNET], False),
], ids=["assessor, fork, audit", "fork then audit", "audit before the fork", "audit not on opus",
        "no audit", "the assessor is not the audit", "sonnet audit, opus call after it",
        "opus call, then a sonnet audit"])
def test_e10_opus_audit_after_self_review(events: list[dict], expected: bool, spaced: bool) -> None:
    assert regex_passes(E10_AUDIT, trace(*events, spaced=spaced)) is expected


@pytest.mark.parametrize("events, expected", [
    ([_FORK, _AUDIT], True),
    ([_ASSESS, _FORK, _AUDIT], False),
    ([_ASSESS_SONNET, _FORK, _AUDIT], False),
    ([tool("Agent", subagent_type="risk-assessor", model="opus", prompt="Assess"), _FORK, _AUDIT], False),
    ([_FORK, _AUDIT_NAMING_ASSESSOR], True),
], ids=["no assessor", "assessor dispatched", "assessor not on opus", "bare agent name", "named in a prompt"])
def test_e05_no_risk_assessor(events: list[dict], expected: bool) -> None:
    assert regex_passes(E05_NO_ASSESSOR, trace(*events)) is expected
    assert regex_passes(E05_NO_ASSESSOR, trace(*events, spaced=True)) is expected
