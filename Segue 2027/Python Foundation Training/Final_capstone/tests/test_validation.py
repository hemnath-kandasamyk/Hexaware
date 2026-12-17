"""TC08: input validation rejects empty and invalid values."""

from __future__ import annotations

import unittest
from datetime import date

from exception.invalid_data_exception import InvalidDataException
from tests.helpers import FIXED_TODAY, add_master, build_service
from util.validators import (
    mask_email,
    mask_name,
    mask_phone,
    parse_date,
    parse_positive_int,
    require_text,
    validate_choice,
    validate_email,
)


class ValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.service = build_service(FIXED_TODAY)
        self.principal, self.purpose, self.category = add_master(self.service)

    def test_empty_name_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            require_text("   ", "Full name")

    def test_invalid_email_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            validate_email("not-an-email")
        with self.assertRaises(InvalidDataException):
            self.service.add_principal("Bad Email", "not-an-email")

    def test_parse_date_accepts_iso_and_day_first_formats(self) -> None:
        self.assertEqual(parse_date("2026-01-15", "Date"), date(2026, 1, 15))
        self.assertEqual(parse_date("15/01/2026", "Date"), date(2026, 1, 15))
        with self.assertRaises(ValueError):
            parse_date("31-02-2026", "Date")

    def test_expiry_before_consent_date_is_rejected(self) -> None:
        with self.assertRaises(InvalidDataException):
            self.service.capture_consent(
                self.principal.principal_id,
                self.purpose.purpose_id,
                FIXED_TODAY,
                date(2025, 1, 1),
            )

    def test_invalid_sensitivity_is_rejected(self) -> None:
        with self.assertRaises(InvalidDataException):
            self.service.add_category("Risky Data", "Extreme")

    def test_invalid_request_type_is_rejected(self) -> None:
        with self.assertRaises(InvalidDataException):
            self.service.raise_request(self.principal.principal_id, "Deletion")

    def test_invalid_status_is_rejected(self) -> None:
        with self.assertRaises(InvalidDataException):
            self.service.update_request_status(1, "Banana")

    def test_positive_integer_validation(self) -> None:
        self.assertEqual(parse_positive_int("42", "ID"), 42)
        with self.assertRaises(ValueError):
            parse_positive_int("0", "ID")
        with self.assertRaises(ValueError):
            parse_positive_int("abc", "ID")

    def test_choice_validation_is_case_insensitive(self) -> None:
        self.assertEqual(validate_choice("high", ("Low", "Medium", "High"), "Sensitivity"), "High")
        with self.assertRaises(ValueError):
            validate_choice("Critical", ("Low", "Medium", "High"), "Sensitivity")

    def test_optional_masking_helpers(self) -> None:
        self.assertEqual(mask_name("Aarav Sharma"), "A**** S*****")
        self.assertEqual(mask_email("aarav@example.com"), "a****@example.com")
        self.assertEqual(mask_phone("+91-9876543210"), "********3210")


if __name__ == "__main__":
    unittest.main()
