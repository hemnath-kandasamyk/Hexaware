"""MongoDB connectivity helper used by the activity log.

``pymongo`` is imported lazily so the whole application can still run in demo
mode when MongoDB is not installed.
"""

from __future__ import annotations

from util.property_reader import PropertyReader


class MongoHelper:
    """Owns the Mongo client and database handle."""

    def __init__(self, settings: PropertyReader) -> None:
        self._settings = settings
        self._client = None
        self._database = None
        self._error = ""
        self._connect()

    def _connect(self) -> None:
        uri = self._settings.get("mongo.uri", "mongodb://localhost:27017")
        db_name = self._settings.get("mongo.database", "privacy_consent_logs")
        timeout_ms = self._settings.get_int("mongo.timeout_ms", 2000)
        try:
            from pymongo import MongoClient
        except ImportError:
            self._error = "pymongo is not installed; activity log will use the local file fallback."
            return

        try:
            client = MongoClient(uri, serverSelectionTimeoutMS=timeout_ms)
            client.admin.command("ping")
            self._client = client
            self._database = client[db_name]
            self._error = ""
        except Exception as exc:
            self._error = f"MongoDB unavailable ({exc}); activity log will use the local file fallback."
            self._client = None
            self._database = None

    @property
    def available(self) -> bool:
        return self._database is not None

    @property
    def database(self):
        return self._database

    @property
    def error(self) -> str:
        return self._error

    def close(self) -> None:
        if self._client is not None:
            try:
                self._client.close()
            finally:
                self._client = None
                self._database = None
