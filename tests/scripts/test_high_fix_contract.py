"""Contract tests for High bug fixes prepared on a branch, and for flaws held back from publishing (#199)."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

ROUTE = "High fix route"
PAGE = Path("skills/triaging-work/high-fix.md")
HOLD = Path("skills/assessing-risk/held-flaws.md")


def text(path: str | Path) -> str:
    return re.sub(r"\s+", " ", Path(path).read_text(encoding="utf-8"))


def line_with(path: str, start: str) -> str:
    found = [line for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip().startswith(start)]
    assert len(found) == 1, (path, start, len(found))
    return found[0]


def part(path: Path, heading: str) -> str:
    raw = path.read_text(encoding="utf-8")
    return re.sub(r"\s+", " ", raw.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0])


# --- the route ------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("condition", [
    "`debugging` reproduced the bug and confirmed its cause",
    "a test, document, contract or commit from before this work says so",
    "Nothing contradicts that source",
    "The source settles every behaviour the fix changes",
    "no stored shape and no public contract",
    "no send, deletion or rewrite that wouldn't otherwise happen",
    "Neither the bug nor the fix is in a file that sets the gates",
])
def test_every_condition_is_on_the_page(condition: str) -> None:
    assert condition in part(PAGE, "Does the fix qualify?")


def test_all_seven_conditions_must_hold() -> None:
    raw = PAGE.read_text(encoding="utf-8").split("\n## Does the fix qualify?\n", 1)[1].split("\n## ", 1)[0]
    assert len(re.findall(r"^\d\. ", raw, re.M)) == 7
    assert "all seven hold" in raw


def test_access_is_only_put_back_to_what_the_source_says() -> None:
    assert "only to match who the source says is allowed" in part(PAGE, "Does the fix qualify?")


def test_a_failed_condition_goes_to_design_and_stops_the_fix() -> None:
    failed = part(PAGE, "When a condition fails")
    assert "at the start, part-way or in code review" in failed
    assert "load `resistance-engine:design`" in failed
    assert "write no more of the fix" in failed
    assert "unmerged" in failed


def test_a_fix_that_rises_to_high_is_checked_then() -> None:
    failed = part(PAGE, "When a condition fails")
    assert "rises to High" in failed and "stays in `build`" in failed
    assert "phase session" in failed and "doesn't qualify" in failed


def test_the_fix_gets_every_check_before_the_hand_off() -> None:
    prepare = part(PAGE, "Prepare the fix")
    for needed in ("one session", "no spec", "failing test", "on a branch", "code review", "survivability", "both lanes",
                   "each condition"):
        assert needed in prepare


def test_it_stops_before_anything_a_revert_does_not_undo() -> None:
    stop = part(PAGE, "Stop for the owner")
    for needed in ("a merge", "a deploy", "real data", "who could be harmed", "must never happen", "quoted source",
                   "can't undo"):
        assert needed in stop
    assert "what the push would trigger" in stop and "can't tell, don't push" in stop


def test_logs_are_committed_before_the_commit_is_named() -> None:
    stop = part(PAGE, "Stop for the owner")
    assert stop.index("Commit the two run logs") < stop.index("name the commit")


def test_approval_names_a_commit_and_nothing_earlier_counts() -> None:
    approval = part(PAGE, "What approves it")
    assert "OWNER_APPROVAL" in approval
    assert "after the hand-off" in approval
    assert "No earlier request and no standing instruction counts" in approval
    assert "Any later change needs a new approval" in approval
    assert "Only the owner's own message" in approval


# --- the hold -------------------------------------------------------------------------------------------------------

def test_the_hold_page_says_what_is_held_and_until_when() -> None:
    page = text(HOLD)
    for needed in ("read, change or destroy what they shouldn't", "gain access", "take the service down",
                   "no push, pull request, issue or comment", "outranks", "until the owner says where", "one session",
                   "the patch"):
        assert needed in page
    assert "--jq .visibility" in page
    assert "anything but `private`" in page
    assert "every repository" in page


@pytest.mark.parametrize("path", ["skills/assessing-risk/SKILL.md", "skills/debugging/SKILL.md",
                                  "skills/triaging-work/SKILL.md", "skills/executing-plans/SKILL.md",
                                  "skills/build/references/phase-sessions.md"])
def test_the_skills_that_could_publish_name_the_hold(path: str) -> None:
    assert re.search(r"held[- ]flaw", text(path)), path


def test_triage_and_tracker_steps_keep_a_held_flaw_off_the_issue() -> None:
    assert "held-flaws.md" in line_with("skills/triaging-work/SKILL.md", "Write it where later stages read it")
    assert "held-flaws.md" in line_with("skills/executing-plans/SKILL.md", "Track every group in the project's tracker")


@pytest.mark.parametrize("heading", ["Issues", "Session completion"])
def test_agents_md_names_the_exception_where_it_says_to_publish(heading: str) -> None:
    section = part(Path("AGENTS.md"), heading)
    assert "until the owner says where it goes" in section


# --- the skills that route to it --------------------------------------------------------------------------------------

@pytest.mark.parametrize("path, start", [
    ("skills/build/SKILL.md", "Tell the owner the triage"),
    ("skills/build/SKILL.md", "- **Phase sessions first:**"),
    ("skills/build/SKILL.md", "- **High at any size**"),
    ("skills/build/SKILL.md", "- **Trivial**"),
    ("skills/build/SKILL.md", "- **Re-triage"),
    ("skills/build/references/phase-sessions.md", "- **Not a High bug fix"),
    ("skills/triaging-work/SKILL.md", "High work goes to `design` whatever its size"),
    ("skills/triaging-work/SKILL.md", "3. **Apply the class's gates**"),
    ("skills/triaging-work/SKILL.md", "5. **Tell the owner"),
    ("skills/triaging-work/SKILL.md", "| Spec |"),
    ("skills/triaging-work/SKILL.md", "| Owner |"),
    ("skills/triaging-work/SKILL.md", "| Spec review |"),
    ("skills/triaging-work/SKILL.md", "Triage is a first guess"),
    ("skills/design/SKILL.md", "- **Small, Trivial, or a Low work item**"),
    ("skills/assessing-risk/SKILL.md", "| **High** |"),
    ("skills/assessing-risk/SKILL.md", "At each point after triage"),
    ("skills/writing-plans/SKILL.md", "9. For Medium and High"),
    ("skills/writing-plans/SKILL.md", "- **High:** a decision that changes behaviour"),
    ("skills/writing-plans/SKILL.md", "- A decision that surfaces during execution"),
    ("skills/writing-plans/references/self-review.md", "2. **Risk register:**"),
    ("skills/executing-plans/SKILL.md", "**PLAN_HOLE:**"),
    ("skills/executing-plans/references/subagents.md", "- Plan holes:"),
    ("README.md", "* **High:** Stop for owner sign-off"),
])
def test_every_routing_line_names_the_route(path: str, start: str) -> None:
    assert ROUTE in line_with(path, start)


# Lines that send High work to a spec, a design or a stop, wherever they are. One that doesn't name the route is
# either new (add the exception) or not about routing (add its start here, with the reason).
SENDS = re.compile(r"\bHigh\b[^\n]*(?:`design`|resistance-engine:design|needs a spec|gets a spec|[Ss]top (?:and ask|for) the owner|"
                   r"unless the class is High|not High)")
NOT_ROUTING = {
    "skills/design/SKILL.md": ["- **A lone Medium or High work item"],  # reached only after the route was ruled out
    "skills/build/SKILL.md": ["- **Feature**, or a **work item**"],  # the "High at any size" line below it has the exception
}


def test_no_skill_sends_high_work_to_a_stop_without_naming_the_route() -> None:
    missed = []
    for path in sorted(Path("skills").rglob("*.md")):
        if path == PAGE or "using-resistance-engine" in path.parts:
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            allowed = any(line.strip().startswith(start) for start in NOT_ROUTING.get(str(path), []))
            if SENDS.search(line) and ROUTE not in line and not allowed:
                missed.append(f"{path}: {line.strip()[:110]}")
    assert missed == []


def test_a_qualifying_fix_goes_ahead_and_a_trivial_one_goes_straight_to_the_change() -> None:
    high = line_with("skills/build/SKILL.md", "- **High at any size**")
    assert "a Trivial one goes to step 4, any other to step 2" in high
    assert "without asking" in part(PAGE, "Prepare the fix")


# --- ship and code review --------------------------------------------------------------------------------------------

SHIP = Path("skills/ship/SKILL.md")


def test_ship_checks_the_hold_and_the_push_before_it_follows_an_instruction() -> None:
    first = part(SHIP, "Before you start")
    held = first.split("**A held flaw.**", 1)[1]
    assert "don't push, open a PR, file or comment, whatever" in held and "Offer only Options 3 and 4" in held
    push = first.split("**A push of High work.**", 1)[1].split("**A held flaw.**", 1)[0]
    assert "you can't tell, don't push" in push
    raw = text(SHIP)
    options = raw.split("### Step 3: Present Options", 1)[1]
    assert options.index("If a flaw is held or High work waits for the owner") < options.index("already say how work is integrated")
    assert "Not for a held flaw" in raw.split("#### Option 2: Push and Create PR", 1)[1].split("```", 1)[0]


def test_ship_takes_the_higher_of_the_triage_record_and_the_code_review() -> None:
    assert "The class is the higher of the triage record" in part(SHIP, "Before you start")


def test_ship_needs_the_latest_approval() -> None:
    merge = part(SHIP, "Before a High fix merges")
    assert "a later `REJECTED` cancels an earlier `APPROVED`" in merge
    assert "with no entry, don't merge" in merge
    assert '"merge it once the tests pass", isn\'t an answer' in merge


def merge_check(repo: Path, approved: str, cwd: Path) -> int:
    raw = SHIP_TEXT.split("## Before a High fix merges", 1)[1].split("```bash\n", 1)[1].split("```", 1)[0]
    command = raw.replace("<approved_commit>", approved).replace("<feature-branch>", "HEAD")
    return subprocess.run(["bash", "-c", command], cwd=cwd, capture_output=True, text=True).returncode


SHIP_TEXT = SHIP.read_text(encoding="utf-8")


@pytest.mark.parametrize("changed, passes", [
    ([".review_log.jsonl"], True), ([".review_log.jsonl", ".run_records.jsonl"], True), ([], True),
    (["src/a.py"], False), ([".gitattributes"], False), ([".review_log.jsonl", "src/a.py"], False),
    (["src/.review_log.jsonl"], False),
], ids=["log", "both logs", "nothing", "source", "gitattributes", "log and source", "a log elsewhere"])
def test_the_merge_check_ignores_only_the_two_run_logs(tmp_path: Path, changed: list[str], passes: bool) -> None:
    def git(*args: str) -> str:
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=tmp_path,
                              check=True, capture_output=True, text=True).stdout.strip()

    git("init", "-q")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("a\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "fix")
    approved = git("rev-parse", "HEAD")
    for name in changed:
        (tmp_path / name).write_text("changed\n", encoding="utf-8")
    git("add", "-A", "-f")
    git("commit", "-qm", "later", "--allow-empty")
    for cwd in (tmp_path, tmp_path / "src"):
        assert (merge_check(tmp_path, approved, cwd) == 0) is passes


def test_the_merge_check_sees_a_submodule_that_git_is_told_to_ignore(tmp_path: Path) -> None:
    def git(*args: str) -> str:
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=tmp_path,
                              check=True, capture_output=True, text=True).stdout.strip()

    git("init", "-q")
    (tmp_path / ".gitmodules").write_text('[submodule "lib"]\n\tpath = lib\n\turl = ./lib\n\tignore = all\n', encoding="utf-8")
    git("add", ".gitmodules")
    git("update-index", "--add", "--cacheinfo", f"160000,{'a' * 40},lib")
    git("commit", "-qm", "fix")
    approved = git("rev-parse", "HEAD")
    git("update-index", "--cacheinfo", f"160000,{'b' * 40},lib")
    git("commit", "-qm", "later")
    assert merge_check(tmp_path, approved, tmp_path) == 1


def test_the_reviewer_checks_each_condition_from_the_source() -> None:
    template = part(Path("skills/reviewing-code/code-reviewer.md"), "High Fix Conditions")
    assert "{HIGH_FIX}" in template
    for needed in ("seven conditions yourself", "predate this work", "disagrees with it", "a second fix", "Critical issue"):
        assert needed in template
    request = text("skills/reviewing-code/SKILL.md")
    assert "`{HIGH_FIX}`" in request
    assert "checked for the High fix route first" in request
    assert "goes to `resistance-engine:design`, and no more of it is written" in request


def test_the_approval_is_only_ever_the_owners_message() -> None:
    page = text("skills/recording-runs/SKILL.md").split("### The owner's approval", 1)[1].split("## Run record", 1)[0]
    assert "only after the owner's own message about the finished fix" in page
    assert "a request made before the hand-off isn't one" in page


def test_mnc4_low_and_medium_gates_are_unchanged() -> None:
    rows = {
        "| Spec |": ["None", "`specifying-work-items` only when the work has behaviour decisions (not when they surface while "
                             "planning with no spec: step 2); written in one pass with defaults applied"],
        "| Owner |": ["Reads the Low entries in the PR",
                      "Reads the *applied unless you object* list at the spec, the plan's `## Assumptions` or the PR; work doesn't wait"],
        "| Spec review |": ["—", "Self-review in a fork, then the `auditor` on Opus (`APPROVED - INDEPENDENT AUDIT`)"],
        "| Survivability |": ["Skipped", "`survivability`"],
    }
    for start, cells in rows.items():
        assert [c.strip() for c in line_with("skills/triaging-work/SKILL.md", start).split("|")[2:4]] == cells
