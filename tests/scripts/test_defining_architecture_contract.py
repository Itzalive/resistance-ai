from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess

import pytest

from arch_delta_support import DOCS_SCRIPT, ENGINE, require_node, run_tool, unique

PACKAGE = ENGINE / "skills" / "defining-architecture"
FILES = [
    "SKILL.md",
    "references/baseline-run.md",
    "references/ARCH_STANDARDS.md",
    "references/ARCH_REVIEW_MANIFEST.md",
    "references/ARCH_RUBRIC.md",
    "references/self-review.md",
    "references/audit.md",
    "references/tools.md",
    "references/records.md",
    "references/amendment.md",
]
FIXTURES = ENGINE / "tests" / "fixtures" / "defining-architecture"
EMPTY = FIXTURES / "empty"
MODELLED = FIXTURES / "modelled"
CLI = ENGINE / "skills" / "recording-runs" / "scripts" / "review-log.py"


def load_cli():
    spec = importlib.util.spec_from_file_location("review_log_cli", CLI)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def package_text() -> str:
    """The skill's own files."""
    paths = sorted(PACKAGE.rglob("*.md"))
    return "".join(path.read_text(encoding="utf-8") for path in paths)


def test_package_files_exist() -> None:
    missing = [name for name in FILES if not (PACKAGE / name).is_file()]
    assert missing == []


def test_description_says_how_it_starts_and_fits() -> None:
    text = (PACKAGE / "SKILL.md").read_text(encoding="utf-8")
    front = text.split("---", 2)[1]
    fields = dict(line.split(":", 1) for line in front.strip().splitlines())
    assert fields["name"].strip() == "defining-architecture"
    description = fields["description"].strip().strip('"')
    assert "Run directly" in description and "design" in description
    assert len(description) <= 200
    assert "user-invocable" not in fields


def test_review_log_names_are_accepted_by_the_cli() -> None:
    cli = load_cli()
    text = package_text()
    skills = set(re.findall(r"--skill[ ]+`?([A-Za-z0-9_-]+)", text))
    phases = set(re.findall(r"--phase[ ]+`?([A-Za-z0-9_-]+)", text))
    assert "defining-architecture" in skills
    assert {"ARCH_REVIEW", "INDEPENDENT_AUDIT"} <= phases
    assert skills <= set(cli.SKILLS)
    assert phases <= set(cli.PHASES)


def test_empty_fixture_has_no_model_and_ten_modules(tmp_path) -> None:
    require_node()
    assert list(EMPTY.rglob("*.c4")) == []
    repo = tmp_path / unique("empty")
    shutil.copytree(EMPTY, repo, ignore=shutil.ignore_patterns("build"))
    overlay = (repo / "ARCHITECTURE_DESIGN.md").read_text(encoding="utf-8")
    command = re.search(r"^deps-command: (.+)$", overlay, re.M).group(1).split()
    subprocess.run(command, cwd=repo, check=True)
    edges = json.loads((repo / "build" / "architecture-deps.json").read_text(encoding="utf-8"))["edges"]
    modules = {source for source, _ in edges}
    assert len(modules) == 10
    assert len({module.split(".")[1] for module in modules}) == 8


def test_modelled_fixture_holds_the_records(tmp_path) -> None:  # AC-16
    require_node()
    repo = tmp_path / unique("modelled")
    shutil.copytree(MODELLED, repo, ignore=shutil.ignore_patterns("build"))
    model = repo / "docs" / "architecture"
    assert not (model / "architecture.md").exists()
    assert (model / "known-gap.json").is_file()
    proc = run_tool("export", "--repo", repo, "--model", "docs/architecture")
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    ids = {element["id"] for element in data["elements"]}
    assert {"shop.events", "shop.refunds", "shop.payments"} <= ids
    cross_cutting = [d for d in data["decisions"] if "obligations" in d]
    assert [(d["id"], d["owner"], d["binds"]) for d in cross_cutting] == [
        ("order-event-format", "shop.events", ["shop.checkout", "shop.orders", "shop.refunds", "shop.reporting"])]
    assert "capabilities" not in cross_cutting[0]
    assert [(c["id"], c["run"], c["approved"] is not None) for c in data["changes"]] == [
        ("2026-11-02-baseline", "baseline", True), ("2026-11-02-order-events", "epic", True)]
    assert data["coverage"]["counts"] == {"modules": 10, "groups": 8}
    in_areas = {element for area in data["areas"] for element in area["elements"]}
    assert ids <= in_areas
    docs = run_tool("check", "--repo", repo, "--model", "docs/architecture", script=DOCS_SCRIPT)
    assert docs.returncode == 0, docs.stdout + docs.stderr


def test_modelled_fixture_check_shows_the_drift(tmp_path) -> None:
    require_node()
    repo = tmp_path / unique("modelled")
    shutil.copytree(MODELLED, repo, ignore=shutil.ignore_patterns("build"))
    deps = repo / "deps" / "dependencies.json"
    proc = run_tool("check", "--repo", repo, "--model", "docs/architecture", "--deps", deps, "--format", "json")
    assert proc.returncode == 1, proc.stderr
    report = json.loads(proc.stdout)
    assert report["gap"]["new"] == [{"from": "shop.checkout", "to": "shop.inventory"}]
    assert report["gap"]["stale"] == []
    assert report["unmapped"] == ["shop.returns.flow"]
    assert report["not_yet_reached"] == [
        {"from": "shop.refunds", "to": "shop.orders"},
        {"from": "shop.refunds", "to": "shop.payments"},
    ]


# The old layout: the model document, its decision log and rule map, and its approval marker read as a gate.
OLD_LAYOUT = re.compile(r"architecture\.md|(?<!design's )decision log only grew|model's rule map"
                        r"|model has `\[ARCH-APPROVED\]`|`\[ARCH-APPROVED\]` or its")


@pytest.mark.parametrize("skill", ["planning-features", "specifying-features", "specifying-work-items",
                                   "finishing-a-development-branch"])
def test_other_skills_read_the_record_layout(skill: str) -> None:
    folder = ENGINE / "skills" / skill
    hits = [f"{path.name}:{number}" for path in sorted(folder.rglob("*.md"))
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1) if OLD_LAYOUT.search(line)]
    assert hits == []


def test_steps_paragraph_keeps_one_step_per_reply_and_each_steps_work():
    """Design §9 (C1), amended by #46 D1: one step per reply except on the light path, which covers steps 4 to 6 only."""
    text = (PACKAGE / "SKILL.md").read_text(encoding="utf-8")
    steps = text.split("## Steps", 1)[1].split("\n1. ", 1)[0]
    for phrase in (
        "except on the light path, each step is its own reply",
        "nothing from the next step is sent with it",
        "Except on the light path, a step with nothing to decide (no cross-cutting decision, no new gap entry) is still presented on its own",
        "An approval covers the step it answers",
    ):
        assert phrase in steps, phrase
    assert steps.count("light path") == 3, "the light path is the only exception, named once per absolute and once as the rule"
    clause = re.search(r"A deadline, the change's size or an earlier sign-off doesn't remove a step's work: (.+?)\.", steps)
    assert clause, "deadline/size/sign-off clause missing"
    for work in ("`check` still runs", "records are still written", "review still comes before `[ARCH-APPROVED]`"):
        assert work in clause.group(1), work
    amendment = (PACKAGE / "references" / "amendment.md").read_text(encoding="utf-8")
    assert "Except on the light path, each of these is its own reply" in amendment


def test_light_path_conditions_are_pinned():
    """#46 D1, D2, D4: the script's verdict, the class, the owner's quoted choice, a clean 2a and no baseline."""
    steps = (PACKAGE / "SKILL.md").read_text(encoding="utf-8").split("## Steps", 1)[1].split("\n1. ", 1)[0]
    rule = steps.split("**Light path:**", 1)[1]
    for phrase in (
        "after the last `change` of step 3",
        "Take the light path only when all of these hold: `light` prints `light`;",
        "the class is Low or Medium (a run with no triage record is High);",
        "the diff request quotes the owner's recorded choice (who, when, and where it was recorded);",
        "2a found nothing; no baseline was needed; 2c refused nothing.",
        "steps 4 to 6 as one reply with one approval",
        "Otherwise each step is its own reply",
    ):
        assert phrase in rule, phrase
    amendment = (PACKAGE / "references" / "amendment.md").read_text(encoding="utf-8")
    assert "run `light` again after any edit that reruns `change`" in amendment
    assert "on `full`, go back to step 4 on its own" in amendment


def test_light_path_keeps_review_and_decisions():
    """#46 D1's last sentence and D3: the decisions binding a touched element are listed, step 7 is unchanged."""
    amendment = (PACKAGE / "references" / "amendment.md").read_text(encoding="utf-8")
    light = amendment.split("**Light path.**", 1)[1].split("\n\n", 1)[0]
    for phrase in (
        "each decision with `obligations` that binds a changed element, and every principle, listed as unchanged",
        "the change document and the area documents",
        "the known gap from the written `check`",
        "the change file's `summary` quotes the owner's choice",
        "Step 7 is unchanged",
    ):
        assert phrase in light, phrase
    tools = (PACKAGE / "references" / "tools.md").read_text(encoding="utf-8")
    assert "architecture-records.mjs light" in tools
