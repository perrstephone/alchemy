# Alchemy

Alchemy is a local-first Flask app for connecting personal media/service accounts,
syncing activity into SQLite, and summarizing that activity into a dashboard.

## Features

- Connector framework for Spotify, Letterboxd, Goodreads, and future services.
- Spotify OAuth with PKCE.
- CSV/JSON import fallbacks for services without dependable public API access.
- Encrypted credential storage backed by SQLite.
- Local analytics for recent activity, top items, connector counts, and media types.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
flask --app run run --debug
```

Open `http://127.0.0.1:5000`.

For Spotify OAuth, create an app in the Spotify developer dashboard and add this
redirect URI:

```text
http://127.0.0.1:5000/spotify/callback
```

## Tests

```powershell
pytest
```
