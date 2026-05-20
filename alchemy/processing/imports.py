from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from io import StringIO

from alchemy.connectors.base import NormalizedRecord, parse_optional_datetime


def parse_import(connector_name: str, filename: str, content: bytes) -> list[NormalizedRecord]:
    text = content.decode("utf-8-sig")
    if filename.lower().endswith(".json"):
        rows = json.loads(text)
        if isinstance(rows, dict):
            rows = rows.get("items") or rows.get("data") or [rows]
    else:
        rows = list(csv.DictReader(StringIO(text)))

    return [_row_to_record(connector_name, row, index) for index, row in enumerate(rows)]


def _row_to_record(
    connector_name: str, row: dict, index: int
) -> NormalizedRecord:
    title = row.get("title") or row.get("name") or row.get("book_title") or row.get("film")
    title = title or f"Imported item {index + 1}"
    external_id = (
        row.get("id")
        or row.get("external_id")
        or row.get("uri")
        or f"{connector_name}:import:{index}:{title}"
    )
    media_type = row.get("media_type") or _default_media_type(connector_name)
    occurred_at = row.get("occurred_at") or row.get("date") or row.get("read_at") or row.get("watched_at")
    return NormalizedRecord(
        kind="activity",
        external_id=str(external_id),
        title=str(title),
        occurred_at=parse_optional_datetime(str(occurred_at)) if occurred_at else datetime.now(timezone.utc),
        media_type=media_type,
        activity_type=row.get("activity_type") or "imported",
        value=float(row["rating"]) if row.get("rating") else None,
        metadata=dict(row),
        raw_payload=dict(row),
    )


def _default_media_type(connector_name: str) -> str:
    if connector_name == "letterboxd":
        return "film"
    if connector_name == "goodreads":
        return "book"
    return "item"

