"""MongoDB activity log with a local JSON-lines fallback.

Primary mode writes one document per successful business operation to MongoDB.
When MongoDB (or pymongo) is unavailable, the same documents are appended to
``data/activity_log.jsonl`` so the menu and the demo still work offline.
"""

from __future__ import annotations

import json
import threading
from datetime import date, datetime, time, timezone
from pathlib import Path
from typing import Any

from util.property_reader import PROJECT_ROOT, PropertyReader


class ActivityLogDao:
    """Insert / find / aggregate activity documents."""

    COLLECTION_NAME = "activity_log"

    def __init__(
        self,
        settings: PropertyReader | None = None,
        fallback_path: str | Path | None = None,
        allow_file_fallback: bool = True,
        use_mongo: bool = True,
    ) -> None:
        self._settings = settings
        self._fallback_path = (
            Path(fallback_path) if fallback_path else PROJECT_ROOT / "data" / "activity_log.jsonl"
        )
        self._collection = None
        self._helper = None
        self._mode = "unavailable"
        self._mongo_error = ""
        self._lock = threading.Lock()

        if use_mongo and settings is not None:
            self._connect_mongo()

        if self._collection is None and allow_file_fallback:
            self._mode = "file"
            self._fallback_path.parent.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------------- setup
    def _connect_mongo(self) -> None:
        from util.mongo_helper import MongoHelper

        self._helper = MongoHelper(self._settings)
        if self._helper.available:
            self._collection = self._helper.database[self.COLLECTION_NAME]
            self._mode = "mongo"
        else:
            self._mongo_error = self._helper.error

    @property
    def mode(self) -> str:
        return self._mode

    @property
    def mongo_error(self) -> str:
        return self._mongo_error

    @property
    def fallback_path(self) -> Path:
        return self._fallback_path

    # ------------------------------------------------------------- writing
    def record(
        self,
        operation: str,
        record_id: int | None = None,
        performed_by: str = "privacy.officer",
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Write one activity document and return it."""
        document = {
            "operation": str(operation).strip().upper(),
            "record_id": int(record_id) if record_id is not None else None,
            "performed_by": performed_by or "privacy.officer",
            "timestamp": datetime.now(timezone.utc)
            .isoformat(timespec="seconds")
            .replace("+00:00", "Z"),
            "details": details or {},
        }
        if self._collection is not None:
            try:
                self._collection.insert_one(dict(document))
                return document
            except Exception as exc:  # fall back instead of crashing the app
                self._mongo_error = f"Mongo insert failed ({exc}); switched to file log."
                self._collection = None
                self._mode = "file"
                self._fallback_path.parent.mkdir(parents=True, exist_ok=True)
        if self._mode == "file":
            self._append(document)
        return document

    def _append(self, document: dict[str, Any]) -> None:
        line = json.dumps(document, default=str, ensure_ascii=False)
        with self._lock:
            with self._fallback_path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")

    # ------------------------------------------------------------- reading
    def _read_file(self) -> list[dict[str, Any]]:
        if not self._fallback_path.exists():
            return []
        documents: list[dict[str, Any]] = []
        with self._fallback_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    documents.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return documents

    def find_by_record(self, record_id: int, limit: int = 50) -> list[dict[str, Any]]:
        """Find activity documents for one record, newest first."""
        if self._collection is not None:
            cursor = (
                self._collection.find({"record_id": int(record_id)})
                .sort("timestamp", -1)
                .limit(limit)
            )
            return [{k: v for k, v in doc.items() if k != "_id"} for doc in cursor]
        documents = [doc for doc in self._read_file() if doc.get("record_id") == int(record_id)]
        documents.sort(key=lambda doc: doc.get("timestamp", ""), reverse=True)
        return documents[:limit]

    def find_by_date_range(
        self,
        start: date | datetime | str,
        end: date | datetime | str,
        limit: int = 200,
    ) -> list[dict[str, Any]]:
        """Find activity between two dates (inclusive), newest first."""
        start_iso = self._to_iso(start, end_of_day=False)
        end_iso = self._to_iso(end, end_of_day=True)
        if self._collection is not None:
            query = {"timestamp": {"$gte": start_iso, "$lte": end_iso}}
            cursor = self._collection.find(query).sort("timestamp", -1).limit(limit)
            return [{k: v for k, v in doc.items() if k != "_id"} for doc in cursor]
        documents = [
            doc
            for doc in self._read_file()
            if start_iso <= str(doc.get("timestamp", "")) <= end_iso
        ]
        documents.sort(key=lambda doc: doc.get("timestamp", ""), reverse=True)
        return documents[:limit]

    def count_by_operation(self) -> list[tuple[str, int]]:
        """Return ``(operation, count)`` pairs, highest count first."""
        if self._collection is not None:
            pipeline = [
                {"$group": {"_id": "$operation", "count": {"$sum": 1}}},
                {"$sort": {"count": -1, "_id": 1}},
            ]
            return [(row["_id"], int(row["count"])) for row in self._collection.aggregate(pipeline)]
        counts: dict[str, int] = {}
        for doc in self._read_file():
            operation = str(doc.get("operation", "UNKNOWN"))
            counts[operation] = counts.get(operation, 0) + 1
        return sorted(counts.items(), key=lambda item: (-item[1], item[0]))

    def recent(self, limit: int = 20) -> list[dict[str, Any]]:
        """Return the most recent activity documents."""
        if self._collection is not None:
            cursor = self._collection.find({}).sort("timestamp", -1).limit(limit)
            return [{k: v for k, v in doc.items() if k != "_id"} for doc in cursor]
        documents = self._read_file()
        documents.sort(key=lambda doc: doc.get("timestamp", ""), reverse=True)
        return documents[:limit]

    def count(self) -> int:
        if self._collection is not None:
            return int(self._collection.count_documents({}))
        return len(self._read_file())

    def close(self) -> None:
        if self._helper is not None:
            self._helper.close()

    # -------------------------------------------------------------- helpers
    @staticmethod
    def _to_iso(value: date | datetime | str, end_of_day: bool) -> str:
        if isinstance(value, datetime):
            moment = value
        elif isinstance(value, date):
            moment = datetime.combine(value, time.max if end_of_day else time.min)
        else:
            text = str(value).strip()
            if "T" in text:
                return text
            return text + ("T23:59:59Z" if end_of_day else "T00:00:00Z")
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=timezone.utc)
        return (
            moment.astimezone(timezone.utc)
            .isoformat(timespec="seconds")
            .replace("+00:00", "Z")
        )
