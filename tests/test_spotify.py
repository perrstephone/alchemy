from datetime import datetime, timezone

from alchemy.connectors.spotify import SpotifyConnector


def test_spotify_recent_item_normalization():
    connector = SpotifyConnector()
    record = connector._normalize_recent_item(
        {
            "played_at": "2026-05-20T10:00:00Z",
            "track": {
                "id": "track-1",
                "name": "A Song",
                "duration_ms": 123000,
                "artists": [{"name": "The Artist"}],
                "album": {"name": "The Album"},
            },
        }
    )

    assert record.external_id == "spotify:play:2026-05-20T10:00:00Z:track-1"
    assert record.title == "A Song - The Artist"
    assert record.activity_type == "played"
    assert record.occurred_at == datetime(2026, 5, 20, 10, 0, tzinfo=timezone.utc)

