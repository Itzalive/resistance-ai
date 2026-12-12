"""#132 checks.py: K1, K2, K18 and the rule fields, on what record writes."""
from __future__ import annotations

import pytest

from retro_support import REPO  # noqa: F401  (puts the scripts folder on sys.path)

import checks  # noqa: E402

INPUTS = ["the reviewer found that the cache was never invalidated after a write to the store",
          "token sk-abcdefghijklmnopqrstuvwxyz0123 leaked in /home/x/notes.txt",
          "order-12345 and a=b were mentioned"]
TREE = {"skills/a/SKILL.md", "docs/specs/2026-12-11-132-retro-of-retros.md"}
COMMITS = {"a" * 40}


def draft(**fields: object) -> dict:
    base = {"kind": "rule", "target": "skills/a/SKILL.md", "owner": "maintainer",
            "evidence": {"items": ["80", "93"], "changes": ["a" * 40], "texts": ["0123456789ab:1"], "groups": []},
            "body": "Invalidate caches on write.", "diff": "",
            "rule": {"rule": "Writes invalidate the cache.", "scope": "skills/a/SKILL.md",
                     "verified_by": "a contract test", "provenance": "items 80 and 93"},
            "links": [], "feedback": None}
    base.update(fields)
    return base


def problems(d: dict) -> list[str]:
    return checks.draft_problems(d, inputs=INPUTS, tree=TREE, commits=COMMITS)


def test_a_clean_draft_passes() -> None:
    assert problems(draft()) == []


@pytest.mark.parametrize("copied", ["sk-abcdefghijklmnopqrstuvwxyz0123", "/home/x/notes.txt", "order-12345", "a=b"])
def test_a_copied_secret_or_path_is_refused(copied: str) -> None:
    out = problems(draft(body=f"See {copied} for details."))
    assert out and copied not in " ".join(out)


def test_eight_shared_words_are_refused() -> None:
    eight = "the cache was never invalidated after a write"
    seven = "the cache was never invalidated after a"
    assert problems(draft(body=f"Note: {eight.upper()}."))
    assert problems(draft(body=f"Note: {seven}.")) == []


def test_a_copied_run_ending_in_a_full_stop_is_refused() -> None:
    assert problems(draft(body="Note that the cache was never invalidated after a write."))


def test_words_split_on_quotes_and_brackets() -> None:
    assert problems(draft(body="(the) `cache` 'was' [never] \"invalidated\" after a write"))


def test_a_path_in_the_tree_and_a_repo_commit_pass() -> None:
    assert problems(draft(body=f"Edit skills/a/SKILL.md, as in {'a' * 40}.")) == []


@pytest.mark.parametrize("missing", ["rule", "scope", "verified_by", "provenance"])
def test_a_rule_missing_a_field_is_refused(missing: str) -> None:
    rule = dict(draft()["rule"])
    del rule[missing]
    assert any(missing in p for p in problems(draft(rule=rule)))


def test_a_rule_with_no_owner_is_refused() -> None:
    assert any("owner" in p for p in problems(draft(owner=None)))


@pytest.mark.parametrize("field, value", [("target", "../x"), ("target", "/abs"), ("kind", "idea"),
                                          ("owner", "me@example.com")])
def test_structured_fields_must_match_their_patterns(field: str, value: str) -> None:
    assert any(field in p for p in problems(draft(**{field: value})))


@pytest.mark.parametrize("token", ["ghp_" + "a1" * 18, "AKIAABCDEFGHIJKLMNOP", "-----BEGIN PRIVATE KEY-----",
                                   "Zm9vYmFyMTIzNDU2Nzg5MGFiY2Rl", "xoxb-1234-abcd"])
def test_secret_shaped_tokens_are_refused_in_every_field(token: str) -> None:
    for field in ("body", "diff"):
        out = problems(draft(**{field: f"x {token} y"}))
        assert out and token not in " ".join(out), (field, out)
    rule = dict(draft()["rule"], scope=f"x {token}")
    assert problems(draft(rule=rule))


@pytest.mark.parametrize("field, value", [("target", "docs/ghp_" + "a1" * 18), ("owner", "ghp_" + "a1" * 18),
                                          ("owner", "AKIAABCDEFGHIJKLMNOP")])
def test_a_forged_target_or_owner_is_refused(field: str, value: str) -> None:
    d = draft(**{field: value})
    if field == "target":
        d["body"] = f"Edit {value}."
    out = problems(d)
    assert out and value not in " ".join(out)
    if field == "target":   # a forged target earns its prose repeat no exemption
        assert any(p.startswith("body: K18") for p in out), out


def test_a_new_dated_target_passes_and_its_prose_repeat_is_exempt() -> None:
    target = "docs/specs/2026-12-11-133-new-thing.md"
    assert problems(draft(target=target, body=f"Create {target}.")) == []


def test_a_secret_like_label_is_refused() -> None:
    assert checks.label_problems("cache bug ghp_" + "a1" * 18, inputs=INPUTS, tree=TREE, commits=COMMITS)
    assert checks.label_problems("sk-abcdefghijklmnopqrstuvwxyz0123", inputs=INPUTS, tree=TREE, commits=COMMITS)
    assert checks.label_problems("cache invalidation on write", inputs=INPUTS, tree=TREE, commits=COMMITS) == []


def test_a_label_copying_a_path_is_refused() -> None:
    assert checks.label_problems("see /home/x/notes.txt", inputs=INPUTS, tree=TREE, commits=COMMITS)


def test_skill_feedback_takes_only_the_allowlist() -> None:
    ok = draft(kind="skill-feedback", target="skills/a/SKILL.md", body="", diff="", rule=None,
               feedback={"lens": "data-integrity", "kind": "lens-gap", "counts": {"items": 2, "changes": 3},
                         "labels": ["item-1", "item-2"]})
    assert problems(ok) == []
    for bad in ({"body": "free text"}, {"feedback": {**ok["feedback"], "question": "What breaks?"}},
                {"feedback": {**ok["feedback"], "labels": ["acme-client"]}},
                {"feedback": {**ok["feedback"], "repository": "o/n"}}):
        assert problems({**ok, **bad}), bad


def test_a_body_over_20_kb_is_refused() -> None:
    assert any("20 KB" in p for p in problems(draft(body="word " * 4100)))
