"""#132 AC33: references/issues.md inherits hosts.md's rules for every tracker entry (K7)."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

REF = Path(__file__).resolve().parents[2] / "skills" / "running-retro-of-retros" / "references" / "issues.md"
TRACKERS = ["github", "gitlab", "jira", "linear", "beads", "none"]


def section(name: str) -> str:
    text = REF.read_text(encoding="utf-8")
    match = re.search(rf"^### `{name}`\n(.*?)(?=^### |\Z)", text, re.DOTALL | re.MULTILINE)
    assert match, name
    return match.group(1)


def test_the_rules_cover_the_repository_credentials_body_and_grants() -> None:
    rules = REF.read_text(encoding="utf-8").split("## ", 2)[1]
    assert "git config --get remote.origin.url" in rules
    assert "environment" in rules and "never on a command line" in rules
    assert "No grants" in rules and "tracker_comments" in rules


@pytest.mark.parametrize("name", ["github", "gitlab", "jira", "linear"])
def test_each_tracker_creates_from_a_file_and_prints_only_the_id(name: str) -> None:
    text = section(name)
    assert "**Create:**" in text and "<file>" in text and "**State:**" in text
    assert "--jq" in text or "python3 -I -c" in text


@pytest.mark.parametrize("name", ["beads", "none"])
def test_beads_and_none_file_nothing(name: str) -> None:
    assert "No issue is filed" in section(name)


def test_every_tracker_has_an_entry() -> None:
    for name in TRACKERS:
        section(name)


def test_store_issue_patterns_appear_verbatim_in_hosts_md() -> None:
    sys.path.insert(0, str(REF.parents[1] / "scripts"))
    import store
    hosts = (REF.parents[2] / "running-retrospectives" / "references" / "hosts.md").read_text(encoding="utf-8")
    for tracker, pattern in store.ISSUE.items():
        assert f"| `{tracker}` | `^{pattern}$` |" in hosts, tracker


def command(text: str, label: str) -> str:
    return next(line for line in text.splitlines() if line.startswith(f"- **{label}:**"))


@pytest.mark.parametrize("name", ["github", "gitlab", "jira", "linear"])
def test_each_tracker_reads_the_body_from_its_file_and_filters_the_reply(name: str) -> None:
    # K7, P3-R2, P3-R3: the body never reaches a command line, and each reply passes a filter that prints one value.
    text = section(name)
    create, state = command(text, "Create"), command(text, "State")
    assert "$(" not in text and "`cat " not in text
    assert "@<file>" in create or "open(sys.argv[2]).read()" in create
    for line, field in ((create, ".number"), (state, ".state")):
        last = re.findall(r"`([^`]+)`", line)[-1].split(" | ")[-1]
        if name == "github":
            assert last.endswith(f"--jq {field}"), line
        else:
            assert last.startswith("python3 -I -c '") and last.count("print(") == 1, line


@pytest.mark.parametrize("name", ["jira", "linear"])
def test_credentials_are_never_spelled_on_a_command_line(name: str) -> None:
    text = section(name)
    assert "as in `hosts.md`" in text and "curl --config -" in REF.read_text(encoding="utf-8")
    assert not re.search(r"\$\{?(JIRA_API_TOKEN|JIRA_EMAIL|LINEAR_API_KEY)", text)
