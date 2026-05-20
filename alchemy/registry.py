from __future__ import annotations

from .connectors.importable import GoodreadsConnector, LetterboxdConnector
from .connectors.spotify import SpotifyConnector


class ConnectorRegistry:
    def __init__(self) -> None:
        self._connectors = {
            connector.name: connector
            for connector in (SpotifyConnector(), LetterboxdConnector(), GoodreadsConnector())
        }

    def all(self):
        return list(self._connectors.values())

    def get(self, name: str):
        return self._connectors[name]


connector_registry = ConnectorRegistry()

