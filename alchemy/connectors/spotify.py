from __future__ import annotations

import base64
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlencode

import requests

from .base import NormalizedRecord, SyncResult, parse_optional_datetime


class SpotifyConnector:
    name = "spotify"
    display_name = "Spotify"
    auth_type = "oauth_pkce"
    required_scopes = ("user-read-recently-played", "user-top-read")
    authorize_url = "https://accounts.spotify.com/authorize"
    token_url = "https://accounts.spotify.com/api/token"
    api_base = "https://api.spotify.com/v1"

    def build_authorization(self, client_id: str, redirect_uri: str) -> dict[str, str]:
        verifier = secrets.token_urlsafe(64)
        digest = hashlib.sha256(verifier.encode("utf-8")).digest()
        challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
        state = secrets.token_urlsafe(24)
        query = urlencode(
            {
                "client_id": client_id,
                "response_type": "code",
                "redirect_uri": redirect_uri,
                "scope": " ".join(self.required_scopes),
                "code_challenge_method": "S256",
                "code_challenge": challenge,
                "state": state,
            }
        )
        return {
            "url": f"{self.authorize_url}?{query}",
            "code_verifier": verifier,
            "state": state,
        }

    def connect(self, credentials: dict[str, Any]) -> dict[str, Any]:
        response = requests.post(
            self.token_url,
            data={
                "client_id": credentials["client_id"],
                "grant_type": "authorization_code",
                "code": credentials["code"],
                "redirect_uri": credentials["redirect_uri"],
                "code_verifier": credentials["code_verifier"],
            },
            timeout=20,
        )
        response.raise_for_status()
        token = response.json()
        return self._with_expiry(credentials, token)

    def refresh_token(self, credentials: dict[str, Any]) -> dict[str, Any]:
        if not credentials.get("refresh_token"):
            return credentials
        response = requests.post(
            self.token_url,
            data={
                "client_id": credentials["client_id"],
                "grant_type": "refresh_token",
                "refresh_token": credentials["refresh_token"],
            },
            timeout=20,
        )
        response.raise_for_status()
        token = response.json()
        return self._with_expiry(credentials, token)

    def sync(self, credentials: dict[str, Any]) -> SyncResult:
        credentials = self._refresh_if_needed(credentials)
        headers = {"Authorization": f"Bearer {credentials['access_token']}"}
        recently_played = requests.get(
            f"{self.api_base}/me/player/recently-played",
            headers=headers,
            params={"limit": 50},
            timeout=20,
        )
        recently_played.raise_for_status()
        payload = recently_played.json()
        records = [self._normalize_recent_item(item) for item in payload.get("items", [])]
        return SyncResult(records=records, raw_payloads=[payload])

    def health_check(self, credentials: dict[str, Any]) -> tuple[bool, str]:
        if not credentials.get("client_id"):
            return False, "Missing Spotify client ID."
        if not credentials.get("access_token"):
            return False, "Spotify OAuth has not been completed."
        return True, "Spotify credentials are configured."

    def _refresh_if_needed(self, credentials: dict[str, Any]) -> dict[str, Any]:
        expires_at = credentials.get("expires_at")
        if not expires_at:
            return credentials
        expires = datetime.fromisoformat(expires_at)
        if expires <= datetime.now(timezone.utc) + timedelta(minutes=2):
            return self.refresh_token(credentials)
        return credentials

    def _with_expiry(
        self, credentials: dict[str, Any], token: dict[str, Any]
    ) -> dict[str, Any]:
        merged = dict(credentials)
        merged.update(token)
        expires_in = int(token.get("expires_in", 3600))
        merged["expires_at"] = (
            datetime.now(timezone.utc) + timedelta(seconds=expires_in)
        ).isoformat()
        return merged

    def _normalize_recent_item(self, item: dict[str, Any]) -> NormalizedRecord:
        track = item.get("track", {})
        artists = ", ".join(artist.get("name", "") for artist in track.get("artists", []))
        title = track.get("name") or "Untitled track"
        label = f"{title} - {artists}" if artists else title
        return NormalizedRecord(
            kind="activity",
            external_id=f"spotify:play:{item.get('played_at')}:{track.get('id')}",
            title=label,
            occurred_at=parse_optional_datetime(item.get("played_at")),
            media_type="track",
            activity_type="played",
            metadata={
                "track_id": track.get("id"),
                "track_name": title,
                "artists": [artist.get("name") for artist in track.get("artists", [])],
                "album": (track.get("album") or {}).get("name"),
                "duration_ms": track.get("duration_ms"),
            },
            raw_payload=item,
        )

