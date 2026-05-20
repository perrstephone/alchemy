from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError

from alchemy.connectors.base import NormalizedRecord, SyncResult
from alchemy.extensions import db
from alchemy.models import Activity, ConnectorAccount, MediaItem, RawPayload, SyncRun
from alchemy.registry import connector_registry
from alchemy.security import CredentialVault


class SyncWorker:
    def __init__(self, vault: CredentialVault | None = None) -> None:
        self.vault = vault or CredentialVault()

    def run_connector(self, connector_name: str) -> SyncRun:
        connector = connector_registry.get(connector_name)
        credentials = self.vault.load(connector_name)
        sync_run = SyncRun(connector_name=connector_name)
        db.session.add(sync_run)
        db.session.commit()
        try:
            result = connector.sync(credentials)
            written = persist_sync_result(connector_name, result, sync_run.id)
            sync_run.status = "success"
            sync_run.records_seen = len(result.records)
            sync_run.records_written = written
            _mark_account(connector_name, "configured", None)
        except Exception as exc:
            sync_run.status = "failed"
            sync_run.error = str(exc)
            _mark_account(connector_name, "error", str(exc))
        finally:
            sync_run.finished_at = datetime.now(timezone.utc)
            db.session.commit()
        return sync_run


def persist_sync_result(
    connector_name: str, result: SyncResult, sync_run_id: int | None = None
) -> int:
    for payload in result.raw_payloads:
        db.session.add(
            RawPayload(
                connector_name=connector_name,
                sync_run_id=sync_run_id,
                source_id=str(payload.get("id") or payload.get("href") or ""),
                payload=payload,
            )
        )
    written = 0
    for record in result.records:
        if _persist_record(connector_name, record):
            written += 1
    db.session.commit()
    return written


def _persist_record(connector_name: str, record: NormalizedRecord) -> bool:
    media = MediaItem.query.filter_by(
        connector_name=connector_name, external_id=record.external_id
    ).one_or_none()
    if media is None:
        media = MediaItem(
            connector_name=connector_name,
            external_id=record.external_id,
            media_type=record.media_type or "item",
            title=record.title,
            details=record.metadata,
        )
        db.session.add(media)
        db.session.flush()

    activity_id = f"{record.activity_type}:{record.external_id}:{record.occurred_at}"
    activity = Activity(
        connector_name=connector_name,
        external_id=activity_id,
        activity_type=record.activity_type or "seen",
        occurred_at=record.occurred_at or datetime.now(timezone.utc),
        media_item_id=media.id,
        value=record.value,
        details=record.metadata,
    )
    db.session.add(activity)
    try:
        db.session.flush()
        return True
    except IntegrityError:
        db.session.rollback()
        return False


def _mark_account(connector_name: str, status: str, error: str | None) -> None:
    account = ConnectorAccount.query.filter_by(name=connector_name).one_or_none()
    if account:
        account.status = status
        account.last_error = error
        if status == "configured":
            account.last_synced_at = datetime.now(timezone.utc)
