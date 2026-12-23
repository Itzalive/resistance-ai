"""What #93 must not change in `ship` (spec MNC2): written against today's text, before any change."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pytest

SHIP = Path(__file__).resolve().parents[2] / "skills" / "ship" / "SKILL.md"

FROZEN = {
    "### Step 1: Verify Tests": "86d6a30e6ba7e91fc0932b257931427fe334aa5a6beaf758188b6eb1edcf6d75",
    # Re-frozen by #159 Task 6: its friction-note line counts survivors that fail round 1.
    # Re-frozen by #63 Task 3: a review-and-ship phase session counts with `tally` and writes no plan fields.
    "### Step 1b: Write the Run Record": "df077fac67021ce832430ec94b5da97606a07af7726966bd05c46e1f72284e57",
    "### Step 1c: Architecture Check": "51ab387a5c40b0417ade905dc007e51faf0104841392d3837ac5178814a3fa4d",
    "### Step 2: Determine Base Branch": "5c226327b372fbd0f6408ae4c9c9fa3f123e24b154343b648bd2b4a0d00ecc31",
    "### Step 3: Present Options": "6c9091957efdfd5527033692097a72eabe1f69b6d0455504c77287b7cad098bb",
    "### Step 4: Execute Choice": "9543e7aa9fef6591c11da7cf410512c58bf5673bbe44f935eabf4b4d62b4ae2e",
    "#### Option 2: Push and Create PR": "2f792c6b34a2f00b250a0586cd02592e29d211c6f764dbff76b8ab54b089b8a5",
    "#### Option 3: Keep As-Is": "29a5db5bea8053c460c678adb0991ca0a9d77f886254deb76715efc53d86ab5c",
}


def sections() -> dict[str, str]:
    parts = re.split(r"(?m)^(#{3,4} .*)$", SHIP.read_text(encoding="utf-8"))
    return {parts[i]: parts[i] + parts[i + 1] for i in range(1, len(parts), 2)}


@pytest.mark.parametrize("heading", list(FROZEN))
def test_mnc2_the_section_is_unchanged(heading: str) -> None:
    text = sections()[heading]
    assert hashlib.sha256(text.encode("utf-8")).hexdigest() == FROZEN[heading], (
        f"{heading} changed: #93 MNC2 freezes it")


def test_mnc2_option_3_keeps_its_worktree() -> None:
    assert "**For Option 3:** Keep worktree." in sections()["### Step 6: Cleanup Worktree"]
