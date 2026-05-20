from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Protocol


@dataclass(frozen=True)
class NormalizedRecord:
    kind: str
    external_id: str
    title: str
    occurred_at: datetime | None = None
    media_type: str | None = None
    activity_type: str | None = None
    value: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    raw_payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class SyncResult:
    records: list[NormalizedRecord] = field(default_factory=list)
    raw_payloads: list[dict[str, Any]] = field(default_factory=list)


class BaseConnector(Protocol):
    name: str
    display_name: str
    auth_type: str
    required_scopes: tuple[str, ...]

    def connect(self, credentials: dict[str, Any]) -> dict[str, Any]:
        ...

    def refresh_token(self, credentials: dict[str, Any]) -> dict[str, Any]:
        ...

    def sync(self, credentials: dict[str, Any]) -> SyncResult:
        ...

    def health_check(self, credentials: dict[str, Any]) -> tuple[bool, str]:
        ...


def parse_optional_datetime(value: str | None) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    cleaned = value.replace("Z", "+00:00")
    return datetime.fromisoformat(cleaned)

