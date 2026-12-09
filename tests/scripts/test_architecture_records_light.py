"""The architecture records tool, `light` (#46 C1b-1): whether a later-stage run's diff is small enough for steps 4 to 6
to be presented as one reply. Each refusing case breaks exactly one limit of an otherwise accepted run."""

from __future__ import annotations

import json
import shutil

import pytest

from arch_delta_support import RECORDS_SCRIPT, error_lines, make_repo, require_node, run_tool, unique, write_json

require_node()

ID = "2026-12-09-x"
REL = f"changes/{ID}.json"


def component(name: str, title: str, code: bool = True) -> str:
    meta = f"      metadata {{\n        code 'shop.{name}'\n      }}\n" if code else ""
    return f"    {name} = component '{title}' {{\n{meta}    }}\n"


def model(parts: dict[str, str], links: list[str]) -> str:
    body = "".join(parts.values()) + "".join(f"    {link}\n" for link in links)
    return f"model {{\n  shop = system 'Shop' {{\n{body}  }}\n}}\n"


BASE_PARTS = {"a": component("a", "A"), "b": component("b", "B"), "c": component("c", "C"),
              "e": component("e", "E", code=False)}
BASE_LINKS = ["a -> b", "a -> c"]
BASE_DEPS = [["shop.a.m", "shop.b.m"], ["shop.b.m", "shop.a.m"]]


def decision(id_: str, binds: list, **extra) -> dict:
    return {"id": id_, "decision": f"Decision {id_}.", "reason": "Because.", "rejected": [], "binds": binds,
            "status": "planned", "evidence": "spec", "sources": ["docs/requests/x.md"], **extra}


D1 = decision("D-1", ["shop.a"])
D9 = decision("D-9", ["shop.c"])
H1 = {"id": "H-1", "what": "Why does a call c?", "binds": ["shop.a"], "evidence": "search"}
C1 = {"id": "C-1", "name": "API", "owner": "shop.a", "bound": ["shop.b"], "obligations": ["O."], "compatibility": None}
GAP_BA = {"from": "shop.b", "to": "shop.a", "reason": "b reads a."}


class Draft:
    """The run's draft model folder, starting from the before copy plus the accepted diff (`c -> b`, D-9)."""

    def __init__(self) -> None:
        self.parts = dict(BASE_PARTS)
        self.links = [*BASE_LINKS, "c -> b"]
        self.decisions = [D1, D9]
        self.holes = [H1]
        self.contracts = [C1]
        self.gap = [GAP_BA]
        self.deps = [list(edge) for edge in BASE_DEPS]


def write_folder(folder, parts, links, decisions, holes, contracts, gap) -> None:
    (folder / "model.c4").write_text(model(parts, links), encoding="utf-8")
    write_json(folder / "decisions" / "x.json", {"title": "X", "decisions": decisions, "holes": holes})
    write_json(folder / "contracts" / "api.json", {"title": "API", "contracts": contracts})
    write_json(folder / "known-gap.json", {"entries": gap})


def light_repo(tmp_path, edit=lambda draft: None, *, run: str = "later-stage", rejected: tuple[str, ...] = ()):
    """A repository whose before copy is in build/before, with the draft written and its change file built."""
    repo = make_repo(tmp_path, None)
    folder = repo / "docs" / "architecture"
    write_folder(folder, BASE_PARTS, BASE_LINKS, [D1], [H1], [C1], [GAP_BA])
    shutil.copytree(folder, repo / "build" / "before")
    draft = Draft()
    edit(draft)
    write_folder(folder, draft.parts, draft.links, draft.decisions, draft.holes, draft.contracts, draft.gap)
    write_json(repo / "build" / "deps.json", {"edges": draft.deps})
    args = ["change", "--repo", repo, "--deps", "build/deps.json", "--name", "x", "--date", "2026-12-09", "--run", run,
            "--asked-by", "specifying-work-items", "--summary", "Adds c -> b.", "--before", "build/before"]
    for text in rejected:
        args += ["--rejected", text]
    proc = run_tool(*args, script=RECORDS_SCRIPT)
    assert proc.returncode == 0, proc.stderr
    return repo


def change_path(repo):
    return repo / "docs" / "architecture" / "changes" / f"{ID}.json"


def edit_change(repo, fn) -> None:
    path = change_path(repo)
    data = json.loads(path.read_text(encoding="utf-8"))
    fn(data)
    write_json(path, data)


def light(repo, *extra: str, name: str = "x"):
    return run_tool("light", "--repo", repo, "--deps", "build/deps.json", "--before", "build/before", "--name", name,
                    "--date", "2026-12-09", *extra, script=RECORDS_SCRIPT)


def test_light_accepts_relationship_and_plain_decision(tmp_path) -> None:
    repo = light_repo(tmp_path)
    data = json.loads(change_path(repo).read_text(encoding="utf-8"))
    assert data["relationships"]["added"] == [{"from": "shop.c", "to": "shop.b", "kind": None, "titles": []}]
    assert data["decisions"]["added"] == ["D-9"]
    proc = light(repo)
    assert (proc.returncode, proc.stdout, proc.stderr) == (0, f"light {REL}\n", "")


def drop_part(name):
    return lambda d: d.parts.pop(name)


def set_part(name, text):
    return lambda d: d.parts.__setitem__(name, text)


def replace_link(old, new):
    def edit(d):
        d.links = [new if link == old else link for link in d.links if not (link == old and new is None)]
    return edit


def both(*edits):
    def edit(d):
        for fn in edits:
            fn(d)
    return edit


REFUSALS = [
    pytest.param(set_part("d", component("d", "D", code=False)), {}, "element shop.d added", id="element-added"),
    pytest.param(set_part("c", component("c", "C2")), {}, "element shop.c changed", id="element-changed"),
    pytest.param(drop_part("e"), {}, "element shop.e removed", id="element-removed"),
    pytest.param(replace_link("a -> c", "a -> c 'reads'"), {}, "relationship shop.a -> shop.c changed",
                 id="relationship-changed"),
    pytest.param(replace_link("a -> c", None), {}, "relationship shop.a -> shop.c removed", id="relationship-removed"),
    pytest.param(lambda d: setattr(d, "decisions", [decision("D-1", ["shop.a"], note="Changed."), D9]), {},
                 "decision D-1 changed", id="decision-changed"),
    pytest.param(lambda d: setattr(d, "decisions", [D9]), {}, "decision D-1 removed", id="decision-removed"),
    pytest.param(lambda d: setattr(d, "decisions", [D1, decision("D-9", ["shop.c"], obligations=["Every c call is logged."])]),
                 {}, "decision D-9 has obligations", id="decision-obligations"),
    pytest.param(lambda d: setattr(d, "holes", [H1, {**H1, "id": "H-2"}]), {}, "hole H-2 added", id="hole-added"),
    pytest.param(lambda d: setattr(d, "holes", [{**H1, "what": "Changed?"}]), {}, "hole H-1 changed", id="hole-changed"),
    pytest.param(lambda d: setattr(d, "holes", []), {}, "hole H-1 removed", id="hole-removed"),
    pytest.param(lambda d: setattr(d, "contracts", [C1, {**C1, "id": "C-2"}]), {}, "contract C-2 added",
                 id="contract-added"),
    pytest.param(lambda d: setattr(d, "contracts", [{**C1, "name": "API 2"}]), {}, "contract C-1 changed",
                 id="contract-changed"),
    pytest.param(lambda d: setattr(d, "contracts", []), {}, "contract C-1 removed", id="contract-removed"),
    pytest.param(both(lambda d: d.deps.append(["shop.c.m", "shop.a.m"]),
                      lambda d: d.gap.append({"from": "shop.c", "to": "shop.a", "reason": "c reads a."})),
                 {}, "gap shop.c -> shop.a added", id="gap-added"),
    pytest.param(lambda d: setattr(d, "gap", [{**GAP_BA, "reason": "b reads a's totals."}]), {},
                 "gap shop.b -> shop.a changed", id="gap-reason-changed"),
    pytest.param(lambda d: setattr(d, "gap", [{**GAP_BA, "close_by": "feature-2"}]), {},
                 "gap shop.b -> shop.a changed", id="gap-close-by-changed"),
    pytest.param(both(lambda d: d.deps.remove(["shop.b.m", "shop.a.m"]), lambda d: setattr(d, "gap", [])),
                 {}, "gap shop.b -> shop.a removed", id="gap-removed"),
    pytest.param(lambda d: d.deps.append(["shop.c.m", "shop.a.m"]), {}, "check exit 1", id="check-exit"),
    pytest.param(lambda d: None, {"run": "epic"}, "run is epic, not later-stage", id="run-kind"),
    pytest.param(both(lambda d: setattr(d, "links", list(BASE_LINKS)), lambda d: setattr(d, "decisions", [D1])),
                 {}, "nothing added", id="nothing-added"),
]


@pytest.mark.parametrize(("edit", "flags", "reason"), REFUSALS)
def test_light_refuses(tmp_path, edit, flags, reason) -> None:
    repo = light_repo(tmp_path, edit, **flags)
    proc = light(repo)
    assert (proc.returncode, proc.stdout, proc.stderr) == (1, f"full {REL}\n  {reason}\n", "")


def test_light_allows_a_recorded_alternative(tmp_path) -> None:
    """`rejected` also holds choices not taken (`records.md`), so it doesn't disqualify a run; a 2c refusal is a text
    condition, and a fully refused request adds nothing."""
    repo = light_repo(tmp_path, rejected=("The nightly job calls payments directly.",))
    proc = light(repo)
    assert (proc.returncode, proc.stdout) == (0, f"light {REL}\n")


def test_light_refuses_an_approved_change_file(tmp_path) -> None:
    repo = light_repo(tmp_path)
    edit_change(repo, lambda data: data.__setitem__("approved", {"by": "Sam Owner", "date": "2026-12-09"}))
    proc = light(repo)
    assert (proc.returncode, proc.stdout) == (1, f"full {REL}\n  already approved\n")


def test_light_lists_every_reason(tmp_path) -> None:
    edit = both(set_part("d", component("d", "D", code=False)), lambda d: d.deps.append(["shop.c.m", "shop.a.m"]),
                lambda d: d.gap.append({"from": "shop.c", "to": "shop.a", "reason": "c reads a."}))
    repo = light_repo(tmp_path, edit, run="epic")
    proc = light(repo)
    assert proc.returncode == 1
    assert proc.stdout == (f"full {REL}\n  run is epic, not later-stage\n  element shop.d added\n"
                           "  gap shop.c -> shop.a added\n")


STALE = "change file differs from the model: run `change` again"


def test_light_refuses_a_hand_edited_change_file(tmp_path) -> None:
    """The verdict is on the files, not on what the change file claims: an element hidden from it is still found."""
    repo = light_repo(tmp_path, set_part("d", component("d", "D", code=False)))
    edit_change(repo, lambda data: data["elements"].__setitem__("added", []))
    proc = light(repo)
    assert (proc.returncode, proc.stdout) == (1, f"full {REL}\n  {STALE}\n")


def test_light_refuses_a_stale_change_file(tmp_path) -> None:
    repo = light_repo(tmp_path)
    folder = repo / "docs" / "architecture"
    draft = Draft()
    draft.parts["d"] = component("d", "D", code=False)
    write_folder(folder, draft.parts, draft.links, draft.decisions, draft.holes, draft.contracts, draft.gap)
    proc = light(repo)
    assert (proc.returncode, proc.stdout) == (1, f"full {REL}\n  {STALE}\n")


def test_light_old_change_file_is_never_light(tmp_path) -> None:
    repo = light_repo(tmp_path)
    edit_change(repo, lambda data: data.pop("relationships"))
    proc = light(repo)
    assert (proc.returncode, proc.stdout) == (1, f"full {REL}\n  {STALE}\n")


def test_light_old_approved_change_file_is_never_light(tmp_path) -> None:
    repo = light_repo(tmp_path)
    edit_change(repo, lambda data: (data.pop("relationships"),
                                    data.__setitem__("approved", {"by": "Sam Owner", "date": "2026-12-09"})))
    proc = light(repo)
    assert (proc.returncode, proc.stdout) == (1, f"full {REL}\n  already approved\n  relationships not listed\n")


def test_light_missing_change_is_bad_input(tmp_path) -> None:
    repo = light_repo(tmp_path)
    proc = light(repo, name="other")
    assert proc.returncode == 2
    assert error_lines(proc) == ["error: bad-input: changes/2026-12-09-other.json: no such change file"]
    assert proc.stdout == ""


@pytest.mark.parametrize("bad", ["../x", "X", "a b"])
def test_light_bad_name_is_bad_input(tmp_path, bad) -> None:
    repo = light_repo(tmp_path)
    proc = light(repo, name=bad)
    assert proc.returncode == 2
    assert error_lines(proc)[0].startswith("error: bad-input: ")
    assert proc.stdout == ""


def test_light_usage(tmp_path) -> None:
    repo = make_repo(tmp_path / unique("u"), None)
    proc = run_tool("light", "--repo", repo, "--deps", "build/deps.json", "--name", "x", script=RECORDS_SCRIPT)
    assert proc.returncode == 2
    assert error_lines(proc) == ["error: usage: --date is required"]
