"""TC05: core logic - lifecycle changes and date calculations."""

from __future__ import annotations

import unittest
from datetime import date, timedelta

from dao.rules import (
    calculate_days_overdue,
    calculate_due_date,
    calculate_retention_end,
)
from entity.consent_record import ConsentRecord
from entity.rights_request import RightsRequest
from exception.consent_not_valid_exception import ConsentNotValidException
from exception.invalid_data_exception import InvalidDataException
from tests.helpers import FIXED_TODAY, add_master, build_service


class CoreLogicTests(unittest.TestCase):
    def setUp(self) -> None:
        self.today = FIXED_TODAY
        self.service = build_service(self.today)
        self.principal, self.purpose, self.category = add_master(self.service)

    def test_due_date_is_request_date_plus_30_days(self) -> None:
        first = self.service.raise_request(
            self.principal.principal_id, "Access", date(2026, 1, 1)
        )
        second = self.service.raise_request(
            self.principal.principal_id, "Access", date(2026, 2, 1)
        )
        self.assertEqual(first.due_date, date(2026, 1, 31))
        self.assertEqual(second.due_date, date(2026, 3, 3))

    def test_retention_calculation_and_days_overdue_for_two_value_sets(self) -> None:
        self.assertEqual(calculate_retention_end(date(2026, 1, 1), 90), date(2026, 4, 1))
        self.assertEqual(calculate_retention_end(date(2025, 12, 15), 30), date(2026, 1, 14))
        self.assertEqual(calculate_days_overdue(date(2026, 1, 1), date(2026, 1, 31)), 30)
        self.assertEqual(calculate_days_overdue(date(2026, 2, 1), date(2026, 1, 31)), 0)

    def test_find_records_past_retention_uses_computed_end_date(self) -> None:
        self.service.set_retention_policy(self.category.category_id, 30, False, "")
        self.service.capture_consent(
            self.principal.principal_id,
            self.purpose.purpose_id,
            self.today - timedelta(days=100),
            self.today + timedelta(days=100),
        )
        rows = self.service.find_records_past_retention()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].retention_end_date, self.today - timedelta(days=70))
        self.assertEqual(rows[0].days_overdue, 70)
        self.assertEqual(rows[0].category_name, self.category.category_name)

    def test_fresh_consent_reactivates_the_same_record(self) -> None:
        first = self.service.capture_consent(
            self.principal.principal_id, self.purpose.purpose_id, self.today - timedelta(days=10)
        )
        self.service.withdraw_consent(
            self.principal.principal_id, self.purpose.purpose_id
        )
        second = self.service.capture_consent(
            self.principal.principal_id,
            self.purpose.purpose_id,
            self.today,
            self.today + timedelta(days=365),
        )
        self.assertEqual(first.consent_id, second.consent_id)
        self.assertEqual(second.status, ConsentRecord.STATUS_ACTIVE)
        self.assertIsNone(second.withdrawn_on)
        self.assertEqual(len(self.service.list_consents()), 1)

    def test_withdrawal_records_the_date(self) -> None:
        self.service.capture_consent(
            self.principal.principal_id, self.purpose.purpose_id, self.today
        )
        withdrawn = self.service.withdraw_consent(
            self.principal.principal_id, self.purpose.purpose_id
        )
        self.assertEqual(withdrawn.withdrawn_on, self.today)

    def test_expired_consent_is_refreshed_and_refused(self) -> None:
        self.service.capture_consent(
            self.principal.principal_id,
            self.purpose.purpose_id,
            self.today - timedelta(days=10),
            self.today - timedelta(days=1),
        )
        count = self.service.refresh_expired_consents()
        self.assertEqual(count, 1)
        consent = self.service.get_consent(
            self.principal.principal_id, self.purpose.purpose_id
        )
        self.assertEqual(consent.status, ConsentRecord.STATUS_EXPIRED)
        with self.assertRaises(ConsentNotValidException):
            self.service.check_processing_permitted(
                self.principal.principal_id, self.purpose.purpose_id
            )

    def test_invalid_status_transition_is_rejected(self) -> None:
        request = self.service.raise_request(
            self.principal.principal_id, "Access", self.today
        )
        self.service.update_request_status(request.request_id, "InProgress", as_of=self.today)
        self.service.update_request_status(request.request_id, "Completed", as_of=self.today)
        with self.assertRaises(InvalidDataException):
            self.service.update_request_status(
                request.request_id, "InProgress", as_of=self.today
            )

    def test_escalation_ignores_final_and_future_requests(self) -> None:
        completed = self.service.raise_request(
            self.principal.principal_id, "Access", self.today - timedelta(days=5)
        )
        self.service.update_request_status(
            completed.request_id, "InProgress", as_of=self.today
        )
        self.service.update_request_status(
            completed.request_id, "Completed", as_of=self.today
        )
        future = self.service.raise_request(
            self.principal.principal_id, "Access", self.today
        )
        escalated = self.service.escalate_overdue_requests(self.today)
        self.assertEqual(escalated, [])
        self.assertEqual(
            self.service.get_request(future.request_id).status,
            RightsRequest.STATUS_RECEIVED,
        )

    def test_due_date_helper_guards_missing_values(self) -> None:
        with self.assertRaises(InvalidDataException):
            calculate_due_date(None)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
