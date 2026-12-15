"""Structure of the writing-skills package: the rules it teaches, applied to itself (#1).

These tests pin structure and the presence of the frontmatter reference, never wording.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parents[2] / "skills" / "writing-skills"
SKILL = SKILL_DIR / "SKILL.md"
CHECKER = SKILL_DIR / "scripts" / "check-skill.py"
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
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


def run_checker(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CHECKER), *args], capture_output=True, text=True, check=False
    )


def test_writing_skills_passes_its_own_checker_strictly() -> None:
    result = run_checker("--strict", str(SKILL_DIR))
    assert result.returncode == 0, result.stdout


def test_frontmatter_grants_only_its_own_script() -> None:
    allowed = frontmatter(skill_text()).get("allowed-tools", "")
    assert allowed == 'Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/check-skill.py" *)'


def make_skill(root: Path, name: str, front: str, body: str = "# Skill\n") -> Path:
    skill = root / name
    skill.mkdir()
    (skill / "SKILL.md").write_text(f"---\n{front}\n---\n{body}", encoding="utf-8")
    return skill


def test_checker_passes_a_well_formed_skill(tmp_path: Path) -> None:
    skill = make_skill(
        tmp_path,
        "checking-things",
        "name: checking-things\ndescription: Checks things. Use when things need checking.",
        "# Checking\n\nLoad [ref.md](ref.md) when a thing is odd.\n",
    )
    (skill / "ref.md").write_text("# Ref\n", encoding="utf-8")
    result = run_checker("--strict", str(skill))
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(
    ("front", "body", "files", "expected"),
    [
        ("name: Bad-Name\ndescription: d", "", {}, "lowercase"),
        ("name: bad-skill\ndescription: d\nuser-invokable: false", "", {}, "unknown frontmatter field"),
        ("name: bad-skill", "", {}, "no description"),
        ("name: bad-skill\ndescription: " + "x" * 1025, "", {}, "limit 1024"),
        (
            "name: bad-skill\ndescription: d\ndisable-model-invocation: true\nuser-invocable: false",
            "",
            {},
            "no way to run",
        ),
        ("name: bad-skill\ndescription: d", "x\n" * 500, {}, "limit 500"),
        ("name: bad-skill\ndescription: d", "[a](missing.md)\n", {}, "missing missing.md"),
        (
            "name: bad-skill\ndescription: d",
            "[a](a.md)\n",
            {"a.md": "[b](b.md)\n", "b.md": "b\n"},
            "one level deep",
        ),
    ],
)
def test_checker_reports_errors(
    tmp_path: Path, front: str, body: str, files: dict[str, str], expected: str
) -> None:
    skill = make_skill(tmp_path, "bad-skill", front, body)
    for name, content in files.items():
        (skill / name).write_text(content, encoding="utf-8")
    result = run_checker(str(skill))
    assert result.returncode == 1
    assert expected in result.stdout


@pytest.mark.parametrize(
    ("body", "files", "expected"),
    [
        ("Run the tests. You MUST.\n", {}, "emphatic words"),
        ("", {"orphan.md": "x\n"}, "not linked from SKILL.md"),
        ("[l](long.md)\n", {"long.md": "x\n" * 101}, "no contents list"),
        ("x" * 20_001, {}, "compaction keeps"),
    ],
)
def test_checker_warns_and_strict_fails(
    tmp_path: Path, body: str, files: dict[str, str], expected: str
) -> None:
    skill = make_skill(tmp_path, "warn-skill", "name: warn-skill\ndescription: d", body)
    for name, content in files.items():
        (skill / name).write_text(content, encoding="utf-8")
    assert run_checker(str(skill)).returncode == 0
    strict = run_checker("--strict", str(skill))
    assert strict.returncode == 1
    assert expected in strict.stdout


RENDERER = SKILL_DIR / "scripts" / "render-graphs.mjs"
DIAGRAM = "# Skill\n\n```dot\ndigraph flow {\n  \"Start\" -> \"Done\";\n}\n```\n"


def run_renderer(script: Path, *args: str, cwd: Path, path_env: str) -> subprocess.CompletedProcess[str]:
    node = shutil.which("node")
    assert node, "node is needed to run render-graphs.mjs"
    return subprocess.run(
        [node, str(script), *args],
        capture_output=True,
        text=True,
        check=False,
        cwd=cwd,
        env={"PATH": path_env},
    )


def test_render_graphs_uses_the_bundled_wasm_graphviz_without_system_dot(tmp_path: Path) -> None:
    skill = make_skill(tmp_path, "diagram-skill", "name: diagram-skill\ndescription: d", DIAGRAM)
    node_dir = str(Path(shutil.which("node") or "node").parent)
    result = run_renderer(RENDERER, str(skill), "--out", str(tmp_path / "out"), cwd=tmp_path, path_env=node_dir)
    assert result.returncode == 0, result.stderr
    assert "@hpcc-js/wasm-graphviz" in result.stdout
    assert (tmp_path / "out" / "flow.svg").read_text(encoding="utf-8").lstrip().startswith(("<svg", "<?xml"))
    default = run_renderer(RENDERER, str(skill), "--combine", cwd=tmp_path, path_env=node_dir)
    assert default.returncode == 0, default.stderr
    assert (skill / "diagrams" / "diagram_skill_combined.svg").is_file()


def test_render_graphs_explains_how_to_install_graphviz_when_none_is_found(tmp_path: Path) -> None:
    lonely = tmp_path / "lonely" / "render-graphs.mjs"
    lonely.parent.mkdir()
    shutil.copy(RENDERER, lonely)
    skill = make_skill(tmp_path, "diagram-skill", "name: diagram-skill\ndescription: d", DIAGRAM)
    empty = tmp_path / "empty-path"
    empty.mkdir()
    node = shutil.which("node")
    assert node
    result = subprocess.run(
        [node, str(lonely), str(skill)],
        capture_output=True,
        text=True,
        check=False,
        cwd=tmp_path,
        env={"PATH": str(empty)},
    )
    assert result.returncode == 3
    assert "npm ci --ignore-scripts" in result.stderr


def test_a_new_rule_deletes_what_it_replaces() -> None:
    # #162 point 6 (D15): skill text must not only grow.
    text = " ".join(SKILL.read_text(encoding="utf-8").split())
    assert "A new rule deletes what it replaces" in text
    assert "the PR names what each added rule removed, or why none could" in text


def test_a_new_rule_needs_a_failure_seen_in_a_run() -> None:
    # #162 point 6 (D15): the rule names what it removes and answers a failure that was seen.
    text = " ".join(SKILL.read_text(encoding="utf-8").split())
    assert "Don't add rules for failures you didn't see, except the steps the skill exists to carry." in text
