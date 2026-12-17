"""TC07: user-defined exceptions, including not-found cases."""

from __future__ import annotations

import unittest
from datetime import date

from exception.consent_not_valid_exception import ConsentNotValidException
from exception.consent_withdrawn_exception import ConsentWithdrawnException
from exception.duplicate_record_exception import DuplicateRecordException
from exception.erasure_refused_exception import ErasureRefusedException
from exception.invalid_data_exception import InvalidDataException
from exception.privacy_exception import PrivacyException
from exception.record_not_found_exception import RecordNotFoundException
from exception.request_overdue_exception import RequestOverdueException
from tests.helpers import FIXED_TODAY, add_master, build_service


class ExceptionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.service = build_service(FIXED_TODAY)
        self.principal, self.purpose, self.category = add_master(self.service)

    def test_unknown_principal_raises_not_found(self) -> None:
        with self.assertRaises(RecordNotFoundException) as context:
            self.service.get_principal(999)
        self.assertEqual(context.exception.entity, "DataPrincipal")
        self.assertEqual(context.exception.record_id, 999)

    def test_unknown_purpose_raises_not_found(self) -> None:
        with self.assertRaises(RecordNotFoundException):
            self.service.capture_consent(self.principal.principal_id, 999)

    def test_unknown_request_raises_not_found(self) -> None:
        with self.assertRaises(RecordNotFoundException):
            self.service.update_request_status(999, "InProgress")

    def test_missing_consent_raises_not_found(self) -> None:
        with self.assertRaises(RecordNotFoundException):
            self.service.get_consent(self.principal.principal_id, self.purpose.purpose_id)

    def test_duplicate_email_is_rejected(self) -> None:
        with self.assertRaises(DuplicateRecordException):
            self.service.add_principal("Clone", self.principal.email)

    def test_duplicate_link_is_rejected(self) -> None:
        with self.assertRaises(DuplicateRecordException):
            self.service.link_purpose_category(
                self.purpose.purpose_id, self.category.category_id
            )

    def test_all_custom_exceptions_share_the_base_class(self) -> None:
        for exception_type in (
            ConsentNotValidException,
            ConsentWithdrawnException,
            RequestOverdueException,
            ErasureRefusedException,
            RecordNotFoundException,
            DuplicateRecordException,
            InvalidDataException,
        ):
            self.assertTrue(issubclass(exception_type, PrivacyException))

    def test_erasure_exception_carries_reason_and_legal_basis(self) -> None:
        error = ErasureRefusedException(
            "Erasure refused for test", category_name="Health Information", legal_basis="Law"
        )
        self.assertEqual(error.reason, "Erasure refused for test")
        self.assertEqual(error.category_name, "Health Information")
        self.assertEqual(error.legal_basis, "Law")
        self.assertEqual(str(error), "Erasure refused for test")

    def test_overdue_exception_carries_request_details(self) -> None:
        error = RequestOverdueException("late", request_id=7, due_date=date(2026, 1, 1))
        self.assertEqual(error.request_id, 7)
        self.assertEqual(error.due_date, date(2026, 1, 1))


if __name__ == "__main__":
    unittest.main()
