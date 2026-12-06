"""bump_version.py keeps package-lock.json in step with the other manifests (#64)."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("bump_version", REPO / "scripts" / "bump_version.py")
bump = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bump)

LOCK = {
    "name": "resistance-engine",
    "version": "0.7.0",
    "lockfileVersion": 3,
    "packages": {
        "": {"name": "resistance-engine", "version": "0.7.0"},
        "node_modules/likec4": {"version": "1.60.0"},
    },
}


def _lock(tmp_path: Path, data: dict = LOCK) -> Path:
    path = tmp_path / "package-lock.json"
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def test_targets_include_package_lock() -> None:
    assert bump.ROOT / "package-lock.json" in bump.TARGETS


def test_package_lock_write_sets_both_fields(tmp_path: Path) -> None:
    path = _lock(tmp_path)
    read, write = bump._package_lock(path)
    path.write_text(write(path.read_text(encoding="utf-8"), "1.2.3"), encoding="utf-8")
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["version"] == "1.2.3"
    assert data["packages"][""]["version"] == "1.2.3"
    assert data["packages"]["node_modules/likec4"]["version"] == "1.60.0"
    assert read() == "1.2.3"


def test_package_lock_read_reports_a_disagreement(tmp_path: Path) -> None:
    data = json.loads(json.dumps(LOCK))
    data["packages"][""]["version"] = "0.6.0"
    read, _ = bump._package_lock(_lock(tmp_path, data))
    assert read() == "0.7.0 / 0.6.0"


def test_repo_manifests_agree() -> None:
    versions = bump.current_versions()
    assert len(set(versions.values())) == 1, versions
