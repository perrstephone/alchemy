from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet
from flask import current_app

from .extensions import db
from .models import EncryptedCredential


class CredentialVault:
    def __init__(self) -> None:
        self._fernet = Fernet(self._load_key())

    def save(self, connector_name: str, payload: dict[str, Any]) -> None:
        data = json.dumps(payload, sort_keys=True).encode("utf-8")
        encrypted = self._fernet.encrypt(data)
        existing = EncryptedCredential.query.filter_by(
            connector_name=connector_name
        ).one_or_none()
        if existing is None:
            db.session.add(
                EncryptedCredential(
                    connector_name=connector_name, encrypted_payload=encrypted
                )
            )
        else:
            existing.encrypted_payload = encrypted
        db.session.commit()

    def load(self, connector_name: str) -> dict[str, Any]:
        existing = EncryptedCredential.query.filter_by(
            connector_name=connector_name
        ).one_or_none()
        if existing is None:
            return {}
        decrypted = self._fernet.decrypt(existing.encrypted_payload)
        return json.loads(decrypted.decode("utf-8"))

    def _load_key(self) -> bytes:
        configured = current_app.config.get("VAULT_KEY")
        if configured:
            return configured.encode("utf-8")

        key_file = current_app.config.get("VAULT_KEY_FILE")
        path = Path(key_file) if key_file else Path(current_app.instance_path) / "vault.key"
        if path.exists():
            return path.read_bytes().strip()

        key = Fernet.generate_key()
        path.parent.mkdir(parents=True, exist_ok=True)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        with os.fdopen(os.open(path, flags, 0o600), "wb") as handle:
            handle.write(key)
        return key

