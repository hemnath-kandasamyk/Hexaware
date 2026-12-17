"""TC06: reports R1-R3 return the expected values."""

from __future__ import annotations

import unittest
from datetime import timedelta
from decimal import Decimal

from dao.in_memory_service_impl import InMemoryPrivacyServiceImpl
from tests.helpers import FIXED_TODAY, add_master, build_service


class ReportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.today = FIXED_TODAY
        self.service = build_service(self.today)
        self.principal, self.purpose, self.category = add_master(self.service)

    def test_r1_consent_rate_per_purpose(self) -> None:
        second = self.service.add_principal("Second", "second@example.com")
        third = self.service.add_principal("Third", "third@example.com")
        empty_purpose = self.service.add_purpose("Empty Purpose")
        for principal in (self.principal, second, third):
            self.service.capture_consent(
                principal.principal_id,
                self.purpose.purpose_id,
                self.today,
                self.today + timedelta(days=200),
            )
        self.service.withdraw_consent(second.principal_id, self.purpose.purpose_id)

        rows = self.service.consent_rate_per_purpose()
        self.assertEqual(len(rows), 2)

        marketing = next(row for row in rows if row.purpose_id == self.purpose.purpose_id)
        self.assertEqual(marketing.total_records, 3)
        self.assertEqual(marketing.active_records, 2)
        self.assertEqual(marketing.consent_rate_pct, Decimal("66.67"))

        empty = next(row for row in rows if row.purpose_id == empty_purpose.purpose_id)
        self.assertEqual(empty.total_records, 0)
        self.assertEqual(empty.active_records, 0)
        self.assertEqual(empty.consent_rate_pct, Decimal("0.00"))

    def test_r2_requests_completed_within_deadline(self) -> None:
        on_time = self.service.raise_request(
            self.principal.principal_id, "Access", self.today - timedelta(days=40)
        )
        self.service.update_request_status(on_time.request_id, "InProgress", as_of=self.today - timedelta(days=20))
        self.service.update_request_status(on_time.request_id, "Completed", as_of=self.today - timedelta(days=20))

        late = self.service.raise_request(
            self.principal.principal_id, "Access", self.today - timedelta(days=40)
        )
        self.service.escalate_overdue_requests(self.today)
        self.service.update_request_status(late.request_id, "Completed", as_of=self.today)

        self.service.raise_request(
            self.principal.principal_id, "Access", self.today - timedelta(days=2)
        )
        rejected = self.service.raise_request(
            self.principal.principal_id, "Erasure", self.today - timedelta(days=1)
        )
        self.service.update_request_status(
            rejected.request_id, "Rejected", "Not applicable", as_of=self.today
        )

        summary = self.service.requests_completed_on_time()
        self.assertEqual(summary.total_requests, 4)
        self.assertEqual(summary.completed_requests, 2)
        self.assertEqual(summary.completed_on_time, 1)
        self.assertEqual(summary.compliance_rate_pct, Decimal("25.00"))

    def test_r2_with_no_requests_returns_zeroes(self) -> None:
        summary = self.service.requests_completed_on_time()
        self.assertEqual(summary.total_requests, 0)
        self.assertEqual(summary.completed_requests, 0)
        self.assertEqual(summary.completed_on_time, 0)
        self.assertEqual(summary.compliance_rate_pct, Decimal("0.00"))

    def test_r3_records_past_retention_matches_fr5(self) -> None:
        legacy = self.service.add_category("Legacy Archive", "Medium")
        self.service.link_purpose_category(self.purpose.purpose_id, legacy.category_id)
        self.service.set_retention_policy(self.category.category_id, 30, False, "")
        self.service.set_retention_policy(legacy.category_id, 3650, False, "")
        self.service.capture_consent(
            self.principal.principal_id,
            self.purpose.purpose_id,
            self.today - timedelta(days=100),
        )

        report_rows = self.service.records_past_retention()
        retention_rows = self.service.find_records_past_retention()
        self.assertEqual(len(report_rows), 1)
        self.assertEqual(report_rows, retention_rows)
        self.assertEqual(report_rows[0].category_name, self.category.category_name)
        self.assertEqual(report_rows[0].days_overdue, 70)

        filtered = self.service.records_past_retention(
            category_id=self.category.category_id
        )
        self.assertEqual(len(filtered), 1)
        excluded = self.service.records_past_retention(category_id=legacy.category_id)
        self.assertEqual(excluded, [])

    def test_seeded_demo_dataset_matches_readme_expectations(self) -> None:
        service = InMemoryPrivacyServiceImpl(
            with_sample_data=True, today_provider=lambda: self.today
        )
        self.assertEqual(len(service.list_principals()), 5)
        self.assertEqual(len(service.list_consents()), 20)
        self.assertEqual(len(service.list_requests()), 8)

        rates = {
            row.purpose_name: row.consent_rate_pct
            for row in service.consent_rate_per_purpose()
        }
        self.assertEqual(rates["Marketing Communications"], Decimal("80.00"))
        self.assertEqual(rates["Account Administration"], Decimal("80.00"))
        self.assertEqual(rates["Analytics and Research"], Decimal("50.00"))
        self.assertEqual(rates["Payment Processing"], Decimal("50.00"))
        self.assertEqual(rates["Healthcare Records"], Decimal("100.00"))

        summary = service.requests_completed_on_time()
        self.assertEqual(summary.total_requests, 8)
        self.assertEqual(summary.completed_requests, 2)
        self.assertEqual(summary.completed_on_time, 1)
        self.assertEqual(summary.compliance_rate_pct, Decimal("12.50"))
        self.assertEqual(len(service.records_past_retention()), 3)


if __name__ == "__main__":
    unittest.main()
