"""#132 AC51: group storage only adds files, so two clones' group writes merge cleanly."""
from __future__ import annotations

from pathlib import Path

from retro_support import BRANCH, branch_files, clone, commit_files, git, init_repo, proposals, with_origin


def test_group_merges_never_conflict_in_text_ids(tmp_path: Path) -> None:
    a = init_repo(tmp_path / "a")
    origin = with_origin(a, tmp_path)
    proposals(a, "fetch")
    commit_files(a, {"groups/g-00000001/label": "x", "groups/g-00000001/0123456789ab-1": ""}, "base")
    git(a, "push", "-q", "origin", BRANCH)
    b = clone(origin, tmp_path / "b")
    proposals(b, "fetch")
    commit_files(a, {"groups/g-00000001/0123456789ab-2": "", "groups/g-00000002/label": "y",
                     "groups/g-00000002/0123456789ab-1": ""}, "a adds")
    proposals(a, "push")
    commit_files(b, {"groups/g-00000001/0123456789ab-3": ""}, "b adds")
    proposals(b, "push")
    files = branch_files(origin)
    assert {"groups/g-00000001/0123456789ab-2", "groups/g-00000001/0123456789ab-3"} <= set(files)
    import store
    groups, _ = store.parse_groups(files)
    assert "0123456789ab:1" in groups["g-00000001"].texts and "0123456789ab:1" not in groups["g-00000002"].texts
