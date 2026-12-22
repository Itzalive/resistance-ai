from __future__ import annotations

import os
import re
from typing import Callable

import pytest

# These two lead the CLI to a live session's transcript and its cursor. They go before collection, so no fixture of
# any scope sees them, and again before each test.
SESSION_VARIABLES = ("CLAUDE_CODE_SESSION_ID", "CLAUDE_CONFIG_DIR")
for _name in SESSION_VARIABLES:
    os.environ.pop(_name, None)


@pytest.fixture(autouse=True)
def no_live_session(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in SESSION_VARIABLES:
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def section_text() -> Callable[[str, str], str]:
    """Extract a markdown section body from a heading."""

    def _section_text(text: str, heading: str) -> str:
        match = re.search(
            rf"^## {re.escape(heading)}\n(.*?)(?=\n## |\Z)", text, re.DOTALL | re.MULTILINE
        )
        assert match, f"missing {heading} section"
        return match.group(1)

    return _section_text
