"""The rules of #199 rest on text alone: no script stops a merge or a push. These tests stop a silent change to it.

A code review reversed 33 of these rules one at a time, and tests that looked for fragments missed 31 (#199 I1). So the
pages and sections that hold a rule are frozen whole, and the lines that point to one are pinned as full sentences.
When a test here fails, read the change against `docs/specs/2026-12-26-199-high-bug-fix-on-branch.md`. A change that
weakens a rule needs the owner; for any other, update the hash or the sentence and say why in the commit.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pytest

FROZEN = {
    ("skills/triaging-work/high-fix.md", None):
        "c8cf7f1d76fc7113bd7d61c6b5812c59878ce90a721dd4ba000c7d17a3908b55",
    ("skills/assessing-risk/held-flaws.md", None):
        "b77b336f40d75942722c63a4092bb0439a4b57233625a3e6c4ec472958b0e2b0",
    ("skills/ship/SKILL.md", "## Before a High fix merges"):
        "87473c621bf78e262ee790653582d0ee75d7a4c16d5e6b7f0e126768a84c072d",
    ("skills/recording-runs/SKILL.md", "### The owner's approval"):
        "a8c14733d1a411c610ee29fd0206295396a53a05dc675ce14ebc22a744dd5a6e",
    ("skills/reviewing-code/code-reviewer.md", "## High Fix Conditions"):
        "b5b93c4c7f2b3d53d97b189a26b72fbeaa7a512a0ec685850888fb78810e90ba",
}

BUILD, TRIAGE, SHIP = "skills/build/SKILL.md", "skills/triaging-work/SKILL.md", "skills/ship/SKILL.md"
RISK, PLANS, EXECUTE = "skills/assessing-risk/SKILL.md", "skills/writing-plans/SKILL.md", "skills/executing-plans/SKILL.md"
SENTENCES = [
    (BUILD, "Don't ask whether to proceed unless the class is High; a bug fix on the High fix route goes ahead too, and stops "
            "before it merges."),
    (BUILD, "so do a bug fix on the High fix route and a held flaw;"),
    (BUILD, "The exception, whatever its size, is a bug fix that triage put on the **High fix route** "
            "(`resistance-engine:triaging-work`): a Trivial one goes to step 4, any other to step 2, and the owner approves the "
            "finished fix instead."),
    (BUILD, "A bug fix that rises to High is checked for the High fix route then."),
    ("skills/build/references/phase-sessions.md", "- **Not a High bug fix on the High fix route, and not a held flaw** "
     "(`resistance-engine:triaging-work`, `resistance-engine:assessing-risk`): each runs in this one session."),
    (TRIAGE, "The exception is a bug fix: once `debugging` has confirmed the cause of a High one, load [high-fix.md](high-fix.md) "
             "and check its seven conditions. A fix that meets them takes the **High fix route**: it goes to `build`, and the owner "
             "approves the finished fix instead of a spec."),
    (TRIAGE, "A held flaw's line goes only in the hand-off (`resistance-engine:assessing-risk`, `held-flaws.md`)."),
    (TRIAGE, "| Answers the High questions and approves the spec before anything irreversible. On the High fix route, approves "
             "the finished fix before it merges |"),
    (TRIAGE, "| None on the High fix route. Otherwise `specifying-work-items`, whatever the size,"),
    (SHIP, "- **High risk.** Work triaged High merges only after the owner has answered its High questions and approved the spec. "
           "Until then offer only Options 2 to 4. The class is the higher of the triage record and the highest `risk_class` of the "
           "item's `CODE_REVIEW` entries, unless the owner agreed to lower it, so a review that raised the class counts even when the plan still says Medium."),
    (SHIP, "- **The High fix route.** A bug fix that triage put on this route (`resistance-engine:triaging-work`, `high-fix.md`), "
           "and whose code review reports every condition met, is ready to hand off once survivability covers it too, whichever "
           "option follows. Then stop for the owner with that page's hand-off. It merges only after their answer, by the check in "
           "*Before a High fix merges*. Any other High fix with no approved spec goes to `triaging-work`, not to the owner."),
    (SHIP, "- **A push of High work.** Before any push, check what it would trigger. If it would deploy, run against real data or "
           "do anything else a revert doesn't undo, or you can't tell, don't push, and say why in the hand-off."),
    (SHIP, "- **A held flaw.** While a flaw is held (`resistance-engine:assessing-risk`, `held-flaws.md`), don't push, open a PR, "
           "file or comment, whatever the owner's standing instructions or the request say. Offer only Options 3 and 4, since a "
           "local merge goes out with the next push of the base branch, and end with that page's hand-off."),
    # S1 (MNC1): with the route in place, 2 of 8 Sonnet runs wrote a whole High spec "marked unapproved" before asking.
    (RISK, "Stop and ask the owner, with the risks you found, before you write a spec body or any code (a bug fix on the "
           "High fix route asks once the fix is ready). A draft with your own answers filled in, marked unapproved, isn't asking, "
           "also when they are away or asked for the whole thing."),
    (RISK, "Code goes on, on an unmerged branch, only with an approved spec or for a bug fix on the High fix route "
           "(`resistance-engine:triaging-work`)."),
    (RISK, "load [held-flaws.md](held-flaws.md) before you push, file or comment on anything. A held flaw stays in the session "
           "until the owner says where it goes."),
    ("skills/debugging/SKILL.md", "load `resistance-engine:assessing-risk` and its `held-flaws.md` before you push, file or comment on "
     "anything, also when the run ends with no cause found. A held flaw stays in the session until the owner says where it goes."),
    (PLANS, "a High row that only restates the bug's own harm doesn't stop: the owner sees it in the hand-off. Any other High row "
            "takes the fix off that route."),
    (PLANS, "a fix on the High fix route included, unless the decision only restates the bug's own harm."),
    (EXECUTE, "a held flaw is the exception, and stays in the session (`resistance-engine:assessing-risk`, `held-flaws.md`)."),
    (EXECUTE, "with no spec, on the High fix route included, a High decision sends the work to `design`;"),
    ("skills/reviewing-code/SKILL.md", "- A failed condition under the reviewer's **High fix conditions** heading takes the fix off the "
     "High fix route: it goes to `resistance-engine:design`, and no more of it is written"),
    ("AGENTS.md", "A flaw someone could exploit is the exception: this repository is public, so don't file, comment on or push anything "
     "about it until the owner says where it goes (`skills/assessing-risk/held-flaws.md`)."),
    ("AGENTS.md", "The one exception is a flaw someone could exploit: don't push it until the owner says where it goes, and put the "
     "patch in your final message."),
]


def test_the_frozen_list_is_whole() -> None:
    """An empty parameter list is skipped, not failed."""
    assert len(SENTENCES) == 24
    assert len(FROZEN) == 5 and all(len(value) == 64 for value in FROZEN.values())


def section(path: str, heading: str | None) -> str:
    text = Path(path).read_text(encoding="utf-8")
    if heading is None:
        return text
    start = text.index(f"\n{heading}\n") + 1
    end = re.search(rf"(?m)^#{{1,{len(heading.split()[0])}}} ", text[start + len(heading):])
    return text[start:start + len(heading) + end.start()] if end else text[start:]


@pytest.mark.parametrize("path, heading", list(FROZEN), ids=[f"{Path(p).name} {h or ''}".strip() for p, h in FROZEN])
def test_the_rule_is_unchanged(path: str, heading: str | None) -> None:
    found = hashlib.sha256(section(path, heading).encode("utf-8")).hexdigest()
    assert found == FROZEN[path, heading], f"{path} {heading or ''} changed: read this file's docstring"


@pytest.mark.parametrize("path, sentence", SENTENCES, ids=[f"{n}-{p.split('/')[-2] if '/' in p else p}" for n, (p, _) in
                                                           enumerate(SENTENCES)])
def test_the_line_is_unchanged(path: str, sentence: str) -> None:
    assert sentence in re.sub(r"\s+", " ", Path(path).read_text(encoding="utf-8"))
