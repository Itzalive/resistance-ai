from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Mailer:
    """Sends mail through the company relay. Tests use the outbox instead."""

    outbox: list[dict] = field(default_factory=list)

    def send(self, to: str, subject: str, body: str, cc: list[str] | None = None) -> None:
        self.outbox.append({"to": to, "subject": subject, "body": body, "cc": cc or []})
