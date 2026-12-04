"""Structure of the writing-skills package: the rules it teaches, applied to itself (#1).

These tests pin structure and the presence of the frontmatter reference, never wording.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parents[2] / "skills" / "writing-skills"
SKILL = SKILL_DIR / "SKILL.md"
MAX_LINES = 500
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
FENCE = re.compile(r"^```.*?^```", re.DOTALL | re.MULTILINE)
INLINE_CODE = re.compile(r"`[^`\n]*`")

# Every Claude Code frontmatter field the skill has to explain (#1 scope, #47, #51).
FIELDS = [
    "description",
    "when_to_use",
    "user-invocable",
    "disable-model-invocation",
    "context: fork",
    "agent",
    "paths",
    "allowed-tools",
    "hooks",
    "model",
    "effort",
]


def frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    assert match, "SKILL.md must open with YAML frontmatter"
    fields = {}
    for line in match.group(1).splitlines():
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields


def skill_text() -> str:
    return SKILL.read_text(encoding="utf-8")


def package_markdown() -> list[Path]:
    return sorted(SKILL_DIR.rglob("*.md"))


def prose(text: str) -> str:
    """Text outside code blocks and inline code, where examples of bad wording live."""
    return INLINE_CODE.sub("", FENCE.sub("", text))


def local_links(text: str) -> list[str]:
    return [link for link in LINK.findall(text) if "://" not in link]


def test_skill_md_is_under_the_documented_line_limit() -> None:
    assert len(skill_text().splitlines()) < MAX_LINES


def test_frontmatter_name_and_description() -> None:
    fields = frontmatter(skill_text())
    assert fields.get("name") == SKILL_DIR.name
    assert NAME.match(fields["name"]) and len(fields["name"]) <= 64
    description = fields.get("description", "")
    assert description, "description is the one recommended field"
    assert len(description) <= 1024
    assert len(description) + len(fields.get("when_to_use", "")) <= 1536


def test_example_skill_names_are_lowercase() -> None:
    for block in FENCE.findall(skill_text()):
        for name in re.findall(r"^name:\s*(\S+)", block, re.MULTILINE):
            assert NAME.match(name), f"example name {name!r} is not lowercase-hyphenated"


@pytest.mark.parametrize("field", FIELDS)
def test_frontmatter_field_is_documented(field: str) -> None:
    assert f"`{field}" in skill_text()


def test_links_from_skill_md_resolve() -> None:
    for link in local_links(skill_text()):
        assert (SKILL_DIR / link).is_file(), f"SKILL.md links to missing {link}"


def test_every_reference_is_linked_from_skill_md() -> None:
    linked = {(SKILL_DIR / link).resolve() for link in local_links(skill_text())}
    for path in package_markdown():
        if path != SKILL:
            assert path.resolve() in linked, f"{path.name} is not linked from SKILL.md"


def test_references_are_one_level_deep() -> None:
    for path in package_markdown():
        if path == SKILL:
            continue
        nested = [
            link
            for link in local_links(path.read_text(encoding="utf-8"))
            if link.endswith(".md")
        ]
        assert nested == [], f"{path.name} sends the reader on to {nested}"


def test_vendored_and_persuasion_files_are_gone() -> None:
    assert not (SKILL_DIR / "anthropic-best-practices.md").exists()
    assert not (SKILL_DIR / "persuasion-principles.md").exists()


@pytest.mark.parametrize("path", package_markdown(), ids=lambda path: path.name)
def test_no_bulletproofing_devices(path: Path) -> None:
    text = prose(path.read_text(encoding="utf-8"))
    assert "| Excuse | Reality |" not in text
    assert not re.search(r"letter of the rules", text, re.IGNORECASE)
    assert not re.search(r"^\*\*No exceptions", text, re.MULTILINE)
    assert not re.search(r"\b(MUST|NEVER|ALWAYS|CRITICAL|MANDATORY)\b", text)
