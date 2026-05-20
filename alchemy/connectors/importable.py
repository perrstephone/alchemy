from __future__ import annotations

from typing import Any

from .base import SyncResult


class ImportOnlyConnector:
    required_scopes: tuple[str, ...] = ()
    auth_type = "api_key_or_import"

    def connect(self, credentials: dict[str, Any]) -> dict[str, Any]:
        return credentials

    def refresh_token(self, credentials: dict[str, Any]) -> dict[str, Any]:
        return credentials

    def sync(self, credentials: dict[str, Any]) -> SyncResult:
        if credentials.get("api_key"):
            return SyncResult()
        raise RuntimeError(
            f"{self.display_name} API credentials are not configured. Use file import."
        )

    def health_check(self, credentials: dict[str, Any]) -> tuple[bool, str]:
        if credentials.get("api_key"):
            return True, f"{self.display_name} API key is stored."
        return True, f"{self.display_name} is ready for CSV/JSON imports."


class LetterboxdConnector(ImportOnlyConnector):
    name = "letterboxd"
    display_name = "Letterboxd"


class GoodreadsConnector(ImportOnlyConnector):
    name = "goodreads"
    display_name = "Goodreads"

