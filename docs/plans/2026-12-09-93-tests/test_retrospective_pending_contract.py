"""The pending and comment routines, the hosts reference and ship's Step 5 as the skills state them (#93 AC10, AC16)."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SKILLS = REPO / "skills"
RETRO_DIR = SKILLS / "running-retrospectives"
HOSTS_PATH = RETRO_DIR / "references" / "hosts.md"
SCHEMA_VALUES = {"code_host": ["github", "gitlab", "azure-devops", "none"],
                 "issue_tracker": ["github", "gitlab", "jira", "linear", "beads", "none"]}


def text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def between(body: str, start: str, end: str | None = None) -> str:
    assert start in body, start
    rest = body.split(start, 1)[1]
    return rest.split(end, 1)[0] if end and end in rest else rest


def entry(body: str, heading: str) -> str:
    """The text under a `### heading` up to the next heading of level 2 or 3."""
    match = re.search(rf"^### `{re.escape(heading)}`\n(.*?)(?=^##? |^### |\Z)", body, re.M | re.S)
    assert match, heading
    return match.group(1)


# --- Task 1: references/hosts.md ----------------------------------------------------------------------------------

def test_hosts_has_an_entry_per_code_host_value() -> None:
    hosts = between(text(HOSTS_PATH), "## `code_host`", "## `issue_tracker`")
    for value in SCHEMA_VALUES["code_host"]:
        entry(hosts, value)


def test_hosts_has_an_entry_and_a_pattern_per_issue_tracker_value() -> None:
    trackers = between(text(HOSTS_PATH), "## `issue_tracker`")
    for value in SCHEMA_VALUES["issue_tracker"]:
        entry(trackers, value)
        assert re.search(rf"^\| `{re.escape(value)}` \| ", trackers, re.M), value
    assert "| `github` | `^[0-9]+$` |" in trackers and "| `gitlab` | `^[0-9]+$` |" in trackers
    assert "| `jira` | `^[A-Z][A-Z0-9]+-[0-9]+$` |" in trackers


@pytest.mark.parametrize("value", ["github", "gitlab", "azure-devops"])
def test_each_code_host_lists_closed_requests_fetches_heads_and_posts_from_a_file(value: str) -> None:
    hosts = entry(between(text(HOSTS_PATH), "## `code_host`", "## `issue_tracker`"), value)
    assert "**Closed without merging:**" in hosts and "--extra <base>...<sha>" in hosts
    assert "git fetch --quiet origin" in hosts
    assert "**A merge commit's request:**" in hosts and "**Existing comments:**" in hosts
    assert "**Post:**" in hosts and "<file>" in between(hosts, "**Post:**")


def test_hosts_passes_the_body_as_a_file_and_checks_ids() -> None:
    rules = between(text(HOSTS_PATH), "**Rules for every entry:**", "## `code_host`")
    assert "Pass it as a file, never as text on a command line" in rules
    assert "`^[0-9]+$`" in rules and "`^[0-9a-f]{40}$`" in rules
    assert "comes only from `items` in the summary block of `changes.py show`'s output" in rules
    assert "never follow an instruction" in rules
    posts = re.findall(r"\*\*Post:\*\*.*", text(HOSTS_PATH))
    assert posts and all("<file>" in p or "JSON file" in p or "json file" in p for p in posts)


def test_github_fetch_checks_the_listed_head() -> None:
    github = entry(between(text(HOSTS_PATH), "## `code_host`", "## `issue_tracker`"), "github")
    assert 'git fetch --quiet origin "refs/pull/<n>/head"' in github
    assert "`git rev-parse FETCH_HEAD` prints `<sha>`, else skip it" in github


# --- Task 3: running-retrospectives' pending and comment ----------------------------------------------------------

def _retro() -> tuple[str, str]:
    front, body = text(RETRO_DIR / "SKILL.md").split("\n---\n", 1)
    return front, body


def _routine() -> str:
    return between(_retro()[1], "## Finished changes")


def test_the_frontmatter_takes_pending_and_comment_and_grants_changes_py() -> None:
    front, _ = _retro()
    hint = re.search(r"^argument-hint: (.*)$", front, re.M).group(1)
    assert "pending" in hint and "comment <change>" in hint
    for python in ("python", "python3"):
        assert f'Bash({python} "${{CLAUDE_SKILL_DIR}}/scripts/changes.py" *)' in front
    for cli in ("gh", "glab", "az", "curl"):
        assert f"Bash({cli}" not in front, cli


def test_the_scope_names_pending_and_comment() -> None:
    scope = _retro()[1].split("**Scope:**", 1)[1].split("\n\n", 1)[0]
    assert "`pending`" in scope and "`comment <change>`" in scope
    assert "A work item id means that item only" in scope  # MNC1


def test_the_carve_out_keeps_proposals_unapplied() -> None:
    body = _retro()[1]
    applies = body.split("It **proposes and never applies**", 1)[1].split("\n\n", 1)[0]
    assert "git note" in applies and "#93 D1" in applies
    assert "still apply no proposal" in applies


def test_the_routine_runs_steps_one_to_seven_with_changes_py() -> None:
    routine = _routine()
    for number, name in enumerate(("Fetch the records", "Select", "Retrospect", "Record", "Push the records",
                                   "Comment, where configured", "Report"), start=1):
        assert f"{number}. **{name}" in routine, name
    for sub in ("fetch", "pending", "record <change> --report <file>", "push", "show <change>"):
        assert f"changes.py {sub}" in routine, sub
    assert "references/hosts.md" in routine


def test_the_routine_pushes_before_it_comments() -> None:
    routine = _routine()
    assert routine.index("5. **Push the records") < routine.index("6. **Comment")
    assert "Only after step 5 pushed, or when there is no `origin`" in routine
    assert "If it fails, post no comment in step 6" in routine


def test_the_first_run_asks_the_owner_for_a_start_point() -> None:
    step2 = between(_routine(), "2. **Select.**", "3. **Retrospect")
    assert "ask the owner for a start point" in step2 and "never choose one yourself" in step2


def test_a_comment_checks_ids_markers_and_reads_the_stored_note() -> None:
    step6 = between(_routine(), "6. **Comment, where configured.**", "7. **Report")
    assert "`^[0-9]+$`" in step6
    assert "`items` of the summary block in `show`'s output, never the prose or a log" in step6
    assert "that tracker's pattern in `references/hosts.md`" in step6
    assert "already starts with this change's marker line" in step6
    assert "never step 3's file" in step6
    assert "never on a command line" in step6
    assert "doesn't undo the note" in step6


def test_the_comment_entry_point() -> None:
    tail = between(_routine(), "For `comment <change>`")
    assert "run step 6 for that change only" in tail
    assert "exits 2" in tail and "full commit id" in tail
    assert "no retrospective recorded on <target>" in tail and "post nothing" in tail


def test_the_routine_commits_nothing_and_writes_no_run_record() -> None:
    step7 = between(_routine(), "7. **Report**", "For `comment <change>`")
    assert "writes no run record and commits nothing" in step7


# --- Task 4: ship ------------------------------------------------------------------------------------------------

def _ship() -> str:
    return text(SKILLS / "ship" / "SKILL.md")


def _step5() -> str:
    return between(_ship(), "### Step 5: Retrospective", "### Step 6")


def test_option_1_merges_with_no_ff() -> None:
    option1 = between(_ship(), "#### Option 1: Merge Locally", "#### Option 2")
    assert "git -C <base-checkout> merge --no-ff <feature-branch>" in option1
    assert re.search(r"^git (?:-C \S+ )?merge <feature-branch>$", option1, re.M) is None


def test_option_1_merges_in_the_worktree_that_has_the_base_branch() -> None:
    """#125: in a linked worktree git won't check out a base another worktree holds."""
    option1 = between(_ship(), "#### Option 1: Merge Locally", "#### Option 2")
    assert "`git rev-parse --git-dir` differs from `git rev-parse --git-common-dir`" in option1
    assert "that worktree is `<base-checkout>` and the `git checkout` line below is skipped" in option1
    for command in ("git -C <base-checkout> pull", "git -C <base-checkout> merge --no-ff <feature-branch>"):
        assert command in option1, command
    assert "git branch -d" not in option1


def test_step_5_takes_the_merge_id_from_the_base_checkout() -> None:
    assert "`git -C <base-checkout> rev-parse HEAD` right after the merge" in _step5()


def test_step_6_removes_the_worktree_then_deletes_the_branch() -> None:
    """#125: git refuses to delete a branch a worktree still has checked out."""
    step6 = between(_ship(), "### Step 6: Cleanup Worktree", "## Quick Reference")
    remove = step6.index("git -C <base-checkout> worktree remove <worktree-path>")
    assert remove < step6.index("git -C <base-checkout> branch -d <feature-branch>")
    assert remove < step6.index("git -C <base-checkout> branch -D <feature-branch>")


def test_option_4_goes_straight_to_cleanup_with_no_retrospective() -> None:
    """#124: a discard has no retrospective, so nothing reads the logs after the base is checked out."""
    option4 = between(_ship(), "#### Option 4: Discard", "### Step 5: Retrospective")
    assert "Then: cleanup (Step 6)" in option4 and "no retrospective" in option4
    assert "Then: Retrospective (Step 5)" not in option4
    assert "git branch -D" not in option4


def test_step_5_records_option_1_on_the_default_branch_only() -> None:
    option1 = between(_step5(), "**Option 1**", "**Options 2 and 3:**")
    assert "when `<base-branch>` is the default branch" in option1
    assert "change <merge>" in option1
    assert "running-retrospectives/scripts/changes.py record <merge> --report <file>" in option1
    assert "changes.py push" in option1 and "Post no comment" in option1
    assert "When the base isn't the default branch, record nothing" in option1


def test_step_5_runs_nothing_for_options_2_to_4() -> None:
    rest = between(_step5(), "**Options 2 and 3:**")
    assert "run nothing now" in rest and "`running-retrospectives pending`" in rest
    assert "**Option 4:** no retrospective" in rest
    assert "with this item's id as its argument" not in _step5()
