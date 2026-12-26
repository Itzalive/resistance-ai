"""Structure and machine interfaces of the two feature skills, and the eval-backed step rules (B14–B16)."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

ENGINE = Path(__file__).resolve().parents[2]
CLI = ENGINE / "skills" / "recording-runs" / "scripts" / "review-log.py"
MAX_SKILL_WORDS = 1000
MAX_DESCRIPTION = 500

PACKAGES = {
    "planning-features": {
        "files": [
            "SKILL.md",
            "references/replan-run.md",
            "references/standards.md",
            "references/FEATURES_REVIEW_MANIFEST.md",
            "references/FEATURES_RUBRIC.md",
            "references/self-review.md",
            "references/audit.md",
        ],
        "phase": "FEATURES_PLAN_REVIEW",
    },
    "specifying-features": {
        "files": [
            "SKILL.md",
            "references/close-run.md",
            "references/standards.md",
            "references/FEATURE_REVIEW_MANIFEST.md",
            "references/FEATURE_RUBRIC.md",
            "references/self-review.md",
            "references/audit.md",
        ],
        "phase": "FEATURE_REVIEW",
    },
}

skill = pytest.mark.parametrize("name", sorted(PACKAGES))


def load_cli():
    spec = importlib.util.spec_from_file_location("review_log_cli", CLI)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def package(name: str) -> Path:
    return ENGINE / "skills" / name


def package_text(name: str) -> str:
    """The skill's own files."""
    paths = sorted(package(name).rglob("*.md"))
    return "".join(path.read_text(encoding="utf-8") for path in paths)


def skill_parts(name: str) -> tuple[dict[str, str], str]:
    text = (package(name) / "SKILL.md").read_text(encoding="utf-8")
    _, front, body = text.split("---", 2)
    fields = dict(line.split(":", 1) for line in front.strip().splitlines())
    return {key.strip(): value.strip().strip('"') for key, value in fields.items()}, body


@skill
def test_package_files_exist(name: str) -> None:
    missing = [file for file in PACKAGES[name]["files"] if not (package(name) / file).is_file()]
    assert missing == []


@skill
def test_frontmatter_names_the_folder_and_its_loader(name: str) -> None:
    fields, _ = skill_parts(name)
    assert fields["name"] == name
    assert "Loaded by the design phase" in fields["description"]
    assert len(fields["description"]) <= 200
    assert fields["user-invocable"] == "false"


@skill
def test_skill_md_fits_the_word_cap(name: str) -> None:
    text = (package(name) / "SKILL.md").read_text(encoding="utf-8")
    assert len(text.split()) <= MAX_SKILL_WORDS


@skill
def test_review_log_names_are_accepted_by_the_cli(name: str) -> None:
    cli = load_cli()
    text = package_text(name)
    skills = set(re.findall(r"--skill[ ]+`?([A-Za-z0-9_-]+)", text))
    phases = set(re.findall(r"--phase[ ]+`?([A-Za-z0-9_-]+)", text))
    assert skills == {name}
    assert {PACKAGES[name]["phase"], "INDEPENDENT_AUDIT"} <= phases
    assert skills <= set(cli.SKILLS)
    assert phases <= set(cli.PHASES)


# B3's lighten (#47 step 10) put each eval-backed rule into the step it governs. These pin them in SKILL.md, which
# outlasts compaction, so a later trim can't drop one without its eval case (F1–F3) failing first.
STEP_RULES = {
    "planning-features": {
        "B14 owner size limit applied, nothing dropped (#196)": r"Apply a size limit the owner gives \(lines, tasks\): record it on the map, split a feature likely to exceed it "
            r"within the ordering rules, naming any still likely over\. Never drop an AC, a test or a gate to fit; "
            r"when only that would fit, ask\.",
        "B15 consolidation first": r"consolidated in the first feature that changes it",
        "B16 decisions first, defaults once": r"\*\*Applied unless you object\*\*",
    },
    "specifying-features": {
        "B14 owner size limit applied, nothing dropped (#196)": r"shards split to any size limit the owner gave, never by dropping an AC, test or gate \(ask instead\)",
        "B15 consolidation first": r"consolidation shard first",
        "B16 decisions first, defaults once": r"\*\*Applied unless you object\*\*",
    },
}


@pytest.mark.parametrize("name, rule", [(n, r) for n, rules in STEP_RULES.items() for r in rules])
def test_step_rules_stay_in_skill_md(name: str, rule: str) -> None:
    _, body = skill_parts(name)
    assert re.search(STEP_RULES[name][rule], body), f"{name}: {rule}"


def test_a_high_part_is_its_own_shard_first() -> None:
    # #162 point 2 and 3 (D6): mixed risk and size are shard triggers for a feature's shard map too.
    skill = " ".join((ENGINE / "skills/specifying-features/SKILL.md").read_text(encoding="utf-8").split())
    assert "a High part is its own shard, goes first, and owns the interface contract the others respect" in skill
    rubric = (ENGINE / "skills/specifying-features/references/FEATURE_RUBRIC.md").read_text(encoding="utf-8")
    assert "- [ ] A High part is its own shard, ordered first, and owns the interface contract the others respect." in rubric
    assert "- [ ] No shard is expected to need more than one design document or more than about eight decisions." in rubric


@pytest.mark.parametrize("path, text", [
    ("planning-features/references/standards.md", "any size limit the owner gave, in their words"),
    ("planning-features/references/FEATURES_RUBRIC.md", "No cost is stated as a target or a cap, except a limit the owner "
     "gave, quoted in the header; no AC, test or gate was dropped to meet it."),
    ("specifying-features/references/standards.md", "any size limit the owner gave (from the map or the request), in their "
     "words"),
    ("specifying-features/references/standards.md", "when only dropping something would fit, ask."),
    ("specifying-features/references/FEATURE_RUBRIC.md", "No cost is stated as a target or a cap, except a limit the owner "
     "gave, quoted in Costing; no AC, test or gate was dropped to meet it."),
])
def test_an_owner_size_limit_reaches_the_auditor(path: str, text: str) -> None:
    # #196: the auditor and later sessions see the files, not the request, so the limit is quoted there.
    assert text in (ENGINE / "skills" / path).read_text(encoding="utf-8")
