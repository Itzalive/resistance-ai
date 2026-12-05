from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Note:
    id: int
    owner: str
    title: str
    body: str
    tags: list[str] = field(default_factory=list)
    created_at: str = ""  # ISO-8601, UTC
