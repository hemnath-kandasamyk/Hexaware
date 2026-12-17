"""Business-rule helpers shared by both service implementations.

Keeping the rules here means the SQL Server implementation and the in-memory
implementation (used for the offline demo and unit tests) cannot drift apart.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from entity.consent_record import ConsentRecord
from exception.consent_not_valid_exception import ConsentNotValidException
from exception.consent_withdrawn_exception import ConsentWithdrawnException
from exception.invalid_data_exception import InvalidDataException

DUE_DAYS = 30

#: BR3 / FR4 allowed workflow transitions.
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "Received": {"InProgress", "Rejected", "Escalated"},
    "InProgress": {"Completed", "Rejected", "Escalated"},
    "Escalated": {"Completed"},
    "Completed": set(),
    "Rejected": set(),
}


def calculate_due_date(request_date: date, days: int = DUE_DAYS) -> date:
    """Due date = request date + 30 calendar days (assumption A2)."""
    if request_date is None:
        raise InvalidDataException("A request date is required to calculate the due date.")
    return request_date + timedelta(days=days)


def calculate_retention_end(collection_date: date, retention_days: int) -> date:
    """Retention end date = collection date + retention period in days."""
    if collection_date is None:
        raise InvalidDataException("A collection date is required to calculate retention.")
    if retention_days is None or retention_days < 0:
        raise InvalidDataException("Retention days must be zero or greater.")
    return collection_date + timedelta(days=retention_days)


def calculate_days_overdue(retention_end: date, as_of: date) -> int:
    """Whole days between the retention end date and the reference date."""
    return max((as_of - retention_end).days, 0)


def percentage(numerator: int, denominator: int) -> Decimal:
    """Percentage rounded to two places; zero when the denominator is zero."""
    if denominator <= 0:
        return Decimal("0.00")
    value = Decimal(numerator) * Decimal("100") / Decimal(denominator)
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def validate_transition(current_status: str, new_status: str) -> None:
    allowed = ALLOWED_TRANSITIONS.get(current_status, set())
    if new_status not in allowed:
        if not allowed:
            raise InvalidDataException(
                f"Request status '{current_status}' is final and cannot change to '{new_status}'."
            )
        raise InvalidDataException(
            f"Cannot move a request from '{current_status}' to '{new_status}'. "
            f"Allowed: {', '.join(sorted(allowed))}."
        )


def ensure_consent_valid(
    consent: ConsentRecord | None,
    principal_id: int,
    purpose_id: int,
    as_of: date,
) -> None:
    """BR1 / BR2 decision table for FR3.

    Raises ``ConsentNotValidException`` or ``ConsentWithdrawnException`` when
    processing must be refused. Returns ``None`` when processing is permitted.
    """
    if consent is None:
        raise ConsentNotValidException(
            f"No consent record exists for principal {principal_id} and purpose {purpose_id}."
        )
    if consent.status == ConsentRecord.STATUS_WITHDRAWN:
        withdrawn = consent.withdrawn_on.isoformat() if consent.withdrawn_on else "unknown date"
        raise ConsentWithdrawnException(
            f"Consent was withdrawn on {withdrawn}; processing is refused immediately (BR2)."
        )
    if consent.status == ConsentRecord.STATUS_EXPIRED:
        raise ConsentNotValidException(
            f"Consent for principal {principal_id} and purpose {purpose_id} has expired."
        )
    if consent.expiry_date is not None and consent.expiry_date < as_of:
        raise ConsentNotValidException(
            f"Consent expired on {consent.expiry_date.isoformat()}; processing is refused."
        )
