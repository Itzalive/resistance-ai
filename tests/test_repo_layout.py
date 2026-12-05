from __future__ import annotations

from pathlib import Path


def test_canonical_repo_contains_release_surfaces() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    required = [
        "README.md",
        "LICENSE",
        "pyproject.toml",
        ".claude-plugin/plugin.json",
        ".claude-plugin/marketplace.json",
        "package.json",
    ]
    missing = [path for path in required if not (repo_root / path).exists()]
    assert missing == []


REPO = Path(__file__).resolve().parents[1]

# Evidence and history live outside the skills, so nothing loads them as instructions (design §9).
EVIDENCE = {
    "defining-architecture": ["pressure-test-evidence.md"],
    "planning-features": ["field-evidence.md"],
    "specifying-features": ["field-evidence.md"],
    "specifying-work-items": ["pressure-test-evidence.md", "investigation-report.md", "latency-compaction-report.md"],
    "writing-plans": ["alignment-check-evidence.md"],
    "systematic-debugging": [
        "CREATION-LOG.md", "test-pressure-1.md", "test-pressure-2.md", "test-pressure-3.md", "test-academic.md"
    ],
}


def test_every_skills_folder_is_a_skill() -> None:
    folders = [p.name for p in (REPO / "skills").iterdir() if p.is_dir() and not (p / "SKILL.md").is_file()]
    assert folders == []


def test_evidence_lives_in_docs_not_in_skills() -> None:
    for skill, names in EVIDENCE.items():
        for name in names:
            assert (REPO / "docs" / "evidence" / skill / name).is_file(), f"{skill}/{name}"
            assert not (REPO / "skills" / skill / name).exists(), f"{skill}/{name}"


def test_shared_tools_live_in_the_skill_that_documents_them() -> None:
    assert (REPO / "skills" / "recording-runs" / "scripts" / "review-log.py").is_file()
    scripts = REPO / "skills" / "defining-architecture" / "scripts"
    for tool in ("architecture-delta", "architecture-docs", "architecture-records"):
        assert (scripts / f"{tool}.mjs").is_file()
    assert (REPO / "skills" / "defining-architecture" / "architecture" / "c4.c4").is_file()
