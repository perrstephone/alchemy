from __future__ import annotations

import os


class Config:
    SECRET_KEY = os.environ.get("ALCHEMY_SECRET_KEY", "dev-local-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "ALCHEMY_DATABASE_URI", "sqlite:///alchemy.sqlite3"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    VAULT_KEY = os.environ.get("ALCHEMY_VAULT_KEY")
    VAULT_KEY_FILE = os.environ.get("ALCHEMY_VAULT_KEY_FILE")
    SPOTIFY_REDIRECT_URI = os.environ.get(
        "SPOTIFY_REDIRECT_URI", "http://127.0.0.1:5000/spotify/callback"
    )


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    VAULT_KEY = "l6ZmX8hO6N_lcljytc9crtrGqhRYLYYu55ET0ihvslE="

