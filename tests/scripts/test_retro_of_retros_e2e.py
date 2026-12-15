"""#132 end to end: select, group, judge and record with stub replies (AC41, AC45, AC46)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from retro_support import BRANCH, WINDOW, branch_files, git, init_repo, proposals, run_script, with_origin


def review(item: str, text: str) -> str:
    return json.dumps({"ts": "2026-01-01T00:00:00Z", "item_id": item, "skill": "reviewing-code", "phase": "CODE_REVIEW",
                       "round": 1, "verdict": "REJECTED", "orchestrator": "m", "reviewer_model": "m",
                       "independence": "fresh-context", "risk_class": "low",
                       "findings": [{"severity": "important", "kind": "real-bug", "text": text}]})


@pytest.fixture
def fixture(tmp_path: Path):
    repo = init_repo(tmp_path / "r")
    with_origin(repo, tmp_path)
    targets = []
    for item, text in (("80", "the cache was not invalidated after a write"), ("93", "a write left a stale cache entry")):
        git(repo, "checkout", "-q", "-b", f"b{item}")
        (repo / ".review_log.jsonl").open("a").write(review(item, text) + "\n")
        git(repo, "add", ".review_log.jsonl")
        git(repo, "commit", "-qm", item)
        git(repo, "checkout", "-q", "main")
        git(repo, "merge", "-q", "--no-ff", "--no-edit", f"b{item}")
        t = git(repo, "rev-parse", "HEAD")
        targets.append(t)
        block = {"version": 1, "change": t, "items": [item], "runs": 0, "friction": {}, "classes": {}, "missed": [],
                 "lens_gaps": [{"lens": "data-integrity", "question": "Was a cache invalidated on write?"}]}
        git(repo, "notes", "--ref", "retrospectives", "add", "-m",
            f"<!-- resistance-engine:retrospective change={t} -->\n# R\n\n<!-- resistance-engine:retrospective-summary\n{json.dumps(block)}\n-->\n", t)
    git(repo, "push", "-q", "origin", "main")
    return repo, targets


def full_run(repo: Path, targets: list[str], *select_flags: str) -> dict:
    proposals(repo, "fetch")
    sel = json.loads(run_script(WINDOW, repo, "select", *select_flags).stdout)
    nonce = sel["nonce"]
    replies = repo / ".retro-of-retros" / "replies" / nonce
    out = json.loads(run_script(WINDOW, repo, "group", "--run", nonce).stdout)
    ids = json.loads(out["block"].split("\n", 1)[1].rsplit("\n", 1)[0])["texts"]
    (replies / "grouper-1-1.json").write_text(json.dumps({"groups": [{"id": "new", "label": "stale cache on write",
                                               "texts": [t["id"] for t in ids]}], "ungrouped": []}))
    assert json.loads(run_script(WINDOW, repo, "group", "--run", nonce).stdout)["done"] is True
    out = json.loads(run_script(WINDOW, repo, "judge", "--run", nonce, "--model", "opus").stdout)
    gid = json.loads(out["block"].split("\n", 1)[1].rsplit("\n", 1)[0])["groups"][0]["id"]
    draft = {"kind": "rule", "target": "skills/a/SKILL.md", "owner": "maintainer",
             "evidence": {"items": ["80", "93"], "changes": targets, "texts": [t["id"] for t in ids], "groups": [gid]},
             "body": "Every write path clears what it cached.", "diff": "",
             "rule": {"rule": "Writes clear cached values.", "scope": "skills/a/SKILL.md",
                      "verified_by": "a unit test per write path", "provenance": "items 80 and 93"},
             "links": [], "feedback": None}
    (replies / "judge-1-1.json").write_text(json.dumps({"drafts": [draft], "matches": [], "judged": [gid]}))
    assert json.loads(run_script(WINDOW, repo, "judge", "--run", nonce, "--model", "opus").stdout)["done"] is True
    return {"select": sel, "record": proposals(repo, "record", "--run", nonce).stdout}


def test_a_full_run_adds_one_proposal_naming_both_items(fixture) -> None:
    repo, targets = fixture
    full_run(repo, targets)
    files = branch_files(repo)
    props = [v for k, v in files.items() if k.startswith("proposals/")]
    assert len(props) == 1 and '"80"' in props[0] and '"93"' in props[0] and '"state": "proposed"' in props[0]


def test_a_full_run_leaves_the_checkout_and_logs_alone(fixture) -> None:
    repo, targets = fixture
    (repo / "app.py").write_text("x = 5\n")
    head, status = git(repo, "rev-parse", "HEAD"), git(repo, "status", "--porcelain")
    log_before = (repo / ".review_log.jsonl").read_text()
    branches = set(git(repo, "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads/").splitlines())
    full_run(repo, targets)
    assert git(repo, "rev-parse", "HEAD") == head and git(repo, "status", "--porcelain") == status
    assert (repo / ".review_log.jsonl").read_text() == log_before and not (repo / ".run_records.jsonl").exists()
    changed = set(git(repo, "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads/").splitlines()) - branches
    assert all(line.startswith(f"refs/heads/{BRANCH} ") for line in changed)


def test_the_scripts_print_what_step_9_reports(fixture) -> None:
    repo, targets = fixture
    out = full_run(repo, targets)
    for key in ("failed_blocks", "changed_notes"):
        assert key in out["select"]
    for word in ("target", "added 1", "updated", "reopened", "held back", "unjudged"):
        assert word in out["record"], word
    assert "the cache was not invalidated" not in out["record"] + json.dumps(out["select"])


def test_a_second_run_finds_nothing_new(fixture) -> None:
    repo, targets = fixture
    full_run(repo, targets)
    proposals(repo, "fetch")
    assert json.loads(run_script(WINDOW, repo, "select").stdout)["nothing_new"] is True


def test_proposals_state_lists_only_that_state(fixture) -> None:
    repo, targets = fixture
    full_run(repo, targets)
    assert "proposed" in proposals(repo, "list", "--state", "proposed").stdout
    assert proposals(repo, "list", "--state", "rejected").stdout.strip() == ""


@pytest.mark.parametrize("flags, ran_by", [(("--scheduled",), "schedule"), ((), "person")])
def test_a_scheduled_run_is_recorded_as_schedule(fixture, flags: tuple, ran_by: str) -> None:
    repo, targets = fixture
    full_run(repo, targets, *flags)
    run_text = next(v for k, v in branch_files(repo).items() if k.startswith("runs/"))
    front_matter = json.loads(run_text.split("\n---\n", 1)[0][4:])
    assert front_matter["ran_by"] == ran_by and front_matter["supersedes"] == []
