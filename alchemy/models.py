from __future__ import annotations

from datetime import datetime, timezone

from .extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ConnectorAccount(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False, index=True)
    display_name = db.Column(db.String(120), nullable=False)
    auth_type = db.Column(db.String(80), nullable=False)
    status = db.Column(db.String(40), nullable=False, default="not_configured")
    last_synced_at = db.Column(db.DateTime(timezone=True))
    last_error = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )


class EncryptedCredential(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    connector_name = db.Column(db.String(80), nullable=False, unique=True, index=True)
    encrypted_payload = db.Column(db.LargeBinary, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )


class SyncRun(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    connector_name = db.Column(db.String(80), nullable=False, index=True)
    status = db.Column(db.String(40), nullable=False, default="running")
    started_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    finished_at = db.Column(db.DateTime(timezone=True))
    records_seen = db.Column(db.Integer, nullable=False, default=0)
    records_written = db.Column(db.Integer, nullable=False, default=0)
    error = db.Column(db.Text)


class RawPayload(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    connector_name = db.Column(db.String(80), nullable=False, index=True)
    sync_run_id = db.Column(db.Integer, db.ForeignKey("sync_run.id"), nullable=True)
    source_id = db.Column(db.String(255), index=True)
    payload = db.Column(db.JSON, nullable=False)
    received_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)


class MediaItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    connector_name = db.Column(db.String(80), nullable=False, index=True)
    external_id = db.Column(db.String(255), nullable=False)
    media_type = db.Column(db.String(80), nullable=False)
    title = db.Column(db.String(255), nullable=False)
    details = db.Column("metadata", db.JSON, nullable=False, default=dict)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )
    __table_args__ = (
        db.UniqueConstraint("connector_name", "external_id", name="uq_media_external"),
    )


class Creator(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    connector_name = db.Column(db.String(80), nullable=False, index=True)
    external_id = db.Column(db.String(255), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    creator_type = db.Column(db.String(80), nullable=False)
    details = db.Column("metadata", db.JSON, nullable=False, default=dict)
    __table_args__ = (
        db.UniqueConstraint("connector_name", "external_id", name="uq_creator_external"),
    )


class Collection(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    connector_name = db.Column(db.String(80), nullable=False, index=True)
    external_id = db.Column(db.String(255), nullable=False)
    title = db.Column(db.String(255), nullable=False)
    collection_type = db.Column(db.String(80), nullable=False)
    details = db.Column("metadata", db.JSON, nullable=False, default=dict)
    __table_args__ = (
        db.UniqueConstraint(
            "connector_name", "external_id", name="uq_collection_external"
        ),
    )


class Activity(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    connector_name = db.Column(db.String(80), nullable=False, index=True)
    external_id = db.Column(db.String(255), nullable=False)
    activity_type = db.Column(db.String(80), nullable=False)
    occurred_at = db.Column(db.DateTime(timezone=True), nullable=False, index=True)
    media_item_id = db.Column(db.Integer, db.ForeignKey("media_item.id"))
    value = db.Column(db.Float)
    details = db.Column("metadata", db.JSON, nullable=False, default=dict)
    media_item = db.relationship("MediaItem")
    __table_args__ = (
        db.UniqueConstraint(
            "connector_name", "external_id", name="uq_activity_external"
        ),
    )


class AnalyticsResult(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    metric_name = db.Column(db.String(120), nullable=False, unique=True)
    payload = db.Column(db.JSON, nullable=False)
    computed_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
