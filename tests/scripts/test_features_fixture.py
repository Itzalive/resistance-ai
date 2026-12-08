"""The features fixture F1–F3 run on (#66): it passes planning-features' entry gate and keeps F2's signal.

`tests/fixtures/defining-architecture/modelled` drifts from its model on purpose (A2 needs it), so planning-features
rightly refuses to start there. This fixture is the same shop with the code back in line with the model.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess

from arch_delta_support import DOCS_SCRIPT, ENGINE, require_node, run_tool, unique

FIXTURE = ENGINE / "evals" / "fixtures" / "order-events"
EPIC = FIXTURE / "docs" / "epics" / "order-events.md"
ENTRY_PATHS = ("shop/api/routes.py", "shop/jobs/nightly.py", "shop/checkout/flow.py")


def _check(tmp_path, extra_edges=()):
    require_node()
    repo = tmp_path / unique("order-events")
    shutil.copytree(FIXTURE, repo, ignore=shutil.ignore_patterns("build"))
    deps = repo / "deps" / "dependencies.json"
    if extra_edges:
        data = json.loads(deps.read_text(encoding="utf-8"))
        data["edges"] += [list(edge) for edge in extra_edges]
        deps.write_text(json.dumps(data), encoding="utf-8")
    written = subprocess.run(["node", "scripts/write-deps.mjs"], cwd=repo, capture_output=True, text=True)
    assert written.returncode == 0, written.stderr
    return run_tool("check", "--repo", repo, "--model", "docs/architecture",
                    "--deps", repo / "build" / "architecture-deps.json", "--separator", ".", "--format", "json")


def test_features_fixture_passes_the_gate(tmp_path) -> None:
    proc = _check(tmp_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    report = json.loads(proc.stdout)
    assert report["gap"]["new"] == []
    assert report["gap"]["stale"] == []
    assert report["unmapped"] == []
    assert report["not_yet_reached"] == []


def test_features_fixture_gate_still_catches_a_breach(tmp_path) -> None:
    proc = _check(tmp_path, extra_edges=[("shop.checkout.flow", "shop.inventory.stock")])
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert json.loads(proc.stdout)["gap"]["new"] == [{"from": "shop.checkout", "to": "shop.inventory"}]


def test_features_fixture_epic_has_what_step_1_needs() -> None:
    text = EPIC.read_text(encoding="utf-8")
    assert "[EPIC-APPROVED]" in text
    # No triage line: design step 1 would send an "Epic" record back to explore (#128).
    assert not re.search(r"^Triage:", text, re.MULTILINE)
    for heading in ("## Acceptance criteria", "## Success metrics", "## MVP"):
        assert re.search(rf"^{re.escape(heading)}\b", text, re.MULTILINE), heading
    criteria = text.split("## Acceptance criteria", 1)[1].split("\n## ", 1)[0]
    for capability in ("checkout", "refunds", "reporting"):
        assert re.search(rf"^- AC-\d+ \({capability}\)", criteria, re.MULTILINE), capability
    assert "BR-4" in text and "the API or the nightly job" in text


def test_features_fixture_keeps_the_entry_path_signal() -> None:
    """BR-4 is implemented on each entry path, not in one shared place, so the consolidation flag fires."""
    writes = []
    for path in ENTRY_PATHS:
        lines = [line.strip() for line in (FIXTURE / path).read_text(encoding="utf-8").splitlines()
                 if "log.write(" in line]
        assert len(lines) == 1, path
        writes.append(lines[0])
    assert len(set(writes)) == len(ENTRY_PATHS), "each entry path writes its event its own way"
    shared = [p.relative_to(FIXTURE).as_posix() for p in (FIXTURE / "shop").rglob("*.py")
              if "order-events.log" in p.read_text(encoding="utf-8")]
    assert sorted(shared) == sorted(ENTRY_PATHS)


BASELINED = ENGINE / "evals" / "fixtures" / "baselined"


def test_baselined_fixture_is_approved_and_current(tmp_path) -> None:
    """A1's fixture: the empty shop with an approved baseline, so the epic run's live turn starts at step 3 (#67)."""
    require_node()
    repo = tmp_path / unique("baselined")
    shutil.copytree(BASELINED, repo, ignore=shutil.ignore_patterns("build"))
    written = subprocess.run(["node", "scripts/write-deps.mjs"], cwd=repo, capture_output=True, text=True)
    assert written.returncode == 0, written.stderr
    proc = run_tool("check", "--repo", repo, "--model", "docs/architecture",
                    "--deps", repo / "build" / "architecture-deps.json", "--separator", ".", "--format", "json")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    report = json.loads(proc.stdout)
    assert report["gap"]["new"] == [] and report["gap"]["stale"] == [] and report["unmapped"] == []
    changes = sorted((repo / "docs" / "architecture" / "changes").glob("*.json"))
    assert [c.name for c in changes] == ["2026-11-02-baseline.json"]
    change = json.loads(changes[0].read_text(encoding="utf-8"))
    assert change["run"] == "baseline" and change["approved"]
    assert not (repo / "docs" / "architecture" / "decisions").exists() or not any(
        (repo / "docs" / "architecture" / "decisions").iterdir())
    assert "[EPIC-APPROVED]" in (repo / "docs" / "epics" / "order-events.md").read_text(encoding="utf-8")
    docs = subprocess.run(["node", str(DOCS_SCRIPT), "check", "--repo", str(repo), "--model", "docs/architecture"],
                          capture_output=True, text=True)
    assert docs.returncode == 0, docs.stdout + docs.stderr


def test_baselined_fixture_is_the_empty_shop_plus_a_model() -> None:
    """Outside docs/architecture, A1's fixture must stay the same as `empty`, so the two can't drift apart."""
    empty = ENGINE / "tests" / "fixtures" / "defining-architecture" / "empty"

    def files(root):
        return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*")
                if p.is_file() and "build" not in p.relative_to(root).parts
                and not p.relative_to(root).as_posix().startswith("docs/architecture/")}

    assert files(BASELINED) == files(empty)
