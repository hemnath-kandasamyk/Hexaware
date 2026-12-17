"""Tests for the MongoDB-style activity log (local fallback mode)."""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dao.activity_log_dao import ActivityLogDao


class ActivityLogTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.log_path = Path(self._temp_dir.name) / "activity_log.jsonl"
        self.dao = ActivityLogDao(settings=None, fallback_path=self.log_path)

    def tearDown(self) -> None:
        self.dao.close()
        self._temp_dir.cleanup()

    def test_insert_document_and_count_by_operation(self) -> None:
        self.assertEqual(self.dao.mode, "file")
        self.dao.record("CAPTURE_CONSENT", 1, details={"purpose": "Marketing"})
        self.dao.record("CAPTURE_CONSENT", 2, details={"purpose": "Analytics"})
        self.dao.record("WITHDRAW_CONSENT", 1, details={"purpose": "Marketing"})
        self.assertEqual(self.dao.count(), 3)
        counts = dict(self.dao.count_by_operation())
        self.assertEqual(counts["CAPTURE_CONSENT"], 2)
        self.assertEqual(counts["WITHDRAW_CONSENT"], 1)

    def test_find_by_record_returns_newest_first(self) -> None:
        self.dao.record("CAPTURE_CONSENT", 5)
        self.dao.record("WITHDRAW_CONSENT", 5)
        self.dao.record("CAPTURE_CONSENT", 6)
        documents = self.dao.find_by_record(5)
        self.assertEqual(len(documents), 2)
        self.assertTrue(all(document["record_id"] == 5 for document in documents))

    def test_find_by_date_range(self) -> None:
        self.dao.record("RAISE_REQUEST", 9)
        start = datetime.now(timezone.utc) - timedelta(days=1)
        end = datetime.now(timezone.utc) + timedelta(days=1)
        documents = self.dao.find_by_date_range(start, end)
        self.assertEqual(len(documents), 1)
        self.assertEqual(documents[0]["operation"], "RAISE_REQUEST")
        empty = self.dao.find_by_date_range(
            datetime.now(timezone.utc) - timedelta(days=10),
            datetime.now(timezone.utc) - timedelta(days=5),
        )
        self.assertEqual(empty, [])

    def test_recent_ignores_malformed_lines(self) -> None:
        self.dao.record("REGISTER_PRINCIPAL", 1)
        with self.log_path.open("a", encoding="utf-8") as handle:
            handle.write("{not valid json}\n")
        self.dao.record("REGISTER_PURPOSE", 2)
        documents = self.dao.recent(10)
        self.assertEqual(len(documents), 2)
        self.assertEqual(
            {document["operation"] for document in documents},
            {"REGISTER_PRINCIPAL", "REGISTER_PURPOSE"},
        )

    def test_record_contains_required_fields(self) -> None:
        document = self.dao.record(
            "WITHDRAW_CONSENT", 12, "privacy.officer", {"principal_id": 4}
        )
        self.assertEqual(document["operation"], "WITHDRAW_CONSENT")
        self.assertEqual(document["record_id"], 12)
        self.assertEqual(document["performed_by"], "privacy.officer")
        self.assertEqual(document["details"]["principal_id"], 4)
        self.assertTrue(document["timestamp"].endswith("Z"))
        stored = json.loads(self.log_path.read_text(encoding="utf-8").strip())
        self.assertEqual(stored["operation"], "WITHDRAW_CONSENT")


if __name__ == "__main__":
    unittest.main()
