"""TC01-TC04: business rules BR1-BR4 (allowed and rejected cases)."""

from __future__ import annotations

import unittest
from datetime import date

from entity.consent_record import ConsentRecord
from entity.rights_request import RightsRequest
from exception.consent_not_valid_exception import ConsentNotValidException
from exception.consent_withdrawn_exception import ConsentWithdrawnException
from exception.erasure_refused_exception import ErasureRefusedException
from exception.request_overdue_exception import RequestOverdueException
from tests.helpers import FIXED_TODAY, add_master, build_service


class BusinessRuleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.today = FIXED_TODAY
        self.service = build_service(self.today)
        self.principal, self.purpose, self.category = add_master(self.service)
        self.service.capture_consent(
            self.principal.principal_id,
            self.purpose.purpose_id,
            self.today.replace(day=5),
            self.today.replace(month=6, day=30),
        )

    # ------------------------------------------------------------------ BR1
    def test_tc01_processing_allowed_with_active_unexpired_consent(self) -> None:
        consent = self.service.check_processing_permitted(
            self.principal.principal_id, self.purpose.purpose_id
        )
        self.assertEqual(consent.status, ConsentRecord.STATUS_ACTIVE)

    def test_tc01_processing_refused_without_consent(self) -> None:
        other = self.service.add_principal("No Consent", "no.consent@example.com")
        with self.assertRaises(ConsentNotValidException) as context:
            self.service.check_processing_permitted(
                other.principal_id, self.purpose.purpose_id
            )
        self.assertIn("No consent record", str(context.exception))

    # ------------------------------------------------------------------ BR2
    def test_tc02_withdrawal_blocks_processing_immediately(self) -> None:
        self.service.withdraw_consent(self.principal.principal_id, self.purpose.purpose_id)
        with self.assertRaises(ConsentWithdrawnException) as context:
            self.service.check_processing_permitted(
                self.principal.principal_id, self.purpose.purpose_id
            )
        self.assertIn("withdrawn", str(context.exception).lower())

    def test_tc02_withdrawing_twice_is_rejected(self) -> None:
        self.service.withdraw_consent(self.principal.principal_id, self.purpose.purpose_id)
        with self.assertRaises(ConsentWithdrawnException):
            self.service.withdraw_consent(
                self.principal.principal_id, self.purpose.purpose_id
            )

    # ------------------------------------------------------------------ BR3
    def test_tc03_overdue_request_can_be_escalated_then_completed(self) -> None:
        request = self.service.raise_request(
            self.principal.principal_id,
            RightsRequest.TYPE_ACCESS,
            date(2025, 12, 1),
        )
        escalated = self.service.escalate_overdue_requests(self.today)
        self.assertEqual(len(escalated), 1)
        self.assertEqual(escalated[0].status, RightsRequest.STATUS_ESCALATED)
        completed = self.service.update_request_status(
            request.request_id, RightsRequest.STATUS_COMPLETED, as_of=self.today
        )
        self.assertEqual(completed.status, RightsRequest.STATUS_COMPLETED)

    def test_tc03_working_on_overdue_request_without_escalation_is_rejected(self) -> None:
        request = self.service.raise_request(
            self.principal.principal_id,
            RightsRequest.TYPE_ACCESS,
            date(2025, 12, 1),
        )
        with self.assertRaises(RequestOverdueException) as context:
            self.service.update_request_status(
                request.request_id, RightsRequest.STATUS_IN_PROGRESS, as_of=self.today
            )
        self.assertEqual(context.exception.request_id, request.request_id)
        self.assertEqual(
            self.service.get_request(request.request_id).status,
            RightsRequest.STATUS_RECEIVED,
        )

    # ------------------------------------------------------------------ BR4
    def test_tc04_erasure_refused_under_legal_hold_and_reason_recorded(self) -> None:
        self.service.set_retention_policy(
            self.category.category_id, 365, True, "Income Tax Act record retention"
        )
        request = self.service.raise_request(
            self.principal.principal_id, RightsRequest.TYPE_ERASURE, self.today
        )
        self.service.update_request_status(
            request.request_id, RightsRequest.STATUS_IN_PROGRESS, as_of=self.today
        )
        with self.assertRaises(ErasureRefusedException) as context:
            self.service.update_request_status(
                request.request_id, RightsRequest.STATUS_COMPLETED, as_of=self.today
            )
        rejected = self.service.get_request(request.request_id)
        self.assertEqual(rejected.status, RightsRequest.STATUS_REJECTED)
        self.assertIn("legal retention", rejected.reason.lower())
        self.assertEqual(context.exception.category_name, self.category.category_name)
        self.assertIn("Income Tax", context.exception.legal_basis)

    def test_tc04_erasure_allowed_without_legal_hold_anonymises_principal(self) -> None:
        self.service.set_retention_policy(self.category.category_id, 30, False, "")
        request = self.service.raise_request(
            self.principal.principal_id, RightsRequest.TYPE_ERASURE, self.today
        )
        self.service.update_request_status(
            request.request_id, RightsRequest.STATUS_IN_PROGRESS, as_of=self.today
        )
        completed = self.service.update_request_status(
            request.request_id, RightsRequest.STATUS_COMPLETED, as_of=self.today
        )
        self.assertEqual(completed.status, RightsRequest.STATUS_COMPLETED)
        principal = self.service.get_principal(self.principal.principal_id)
        self.assertIn("ANONYMISED", principal.full_name)
        consent = self.service.get_consent(
            self.principal.principal_id, self.purpose.purpose_id
        )
        self.assertEqual(consent.status, ConsentRecord.STATUS_WITHDRAWN)


if __name__ == "__main__":
    unittest.main()
