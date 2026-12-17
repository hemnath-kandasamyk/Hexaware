"""Service contract for the privacy consent domain.

One abstract operation per functional requirement (FR1-FR5), plus the three
reports (R1-R3) and a few read helpers used by the console menu.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from entity.consent_record import ConsentRecord
from entity.data_category import DataCategory
from entity.data_principal import DataPrincipal
from entity.processing_purpose import ProcessingPurpose
from entity.purpose_data_category import PurposeDataCategory
from entity.report_rows import ConsentRateRow, RequestDeadlineSummary, RetentionRecordRow
from entity.retention_policy import RetentionPolicy
from entity.rights_request import RightsRequest


class PrivacyService(ABC):
    """Abstract service contract implemented in :mod:`dao`."""

    # ------------------------------------------------------------------ FR1
    @abstractmethod
    def add_principal(
        self,
        full_name: str,
        email: str,
        phone: str = "",
        registered_on: date | None = None,
    ) -> DataPrincipal:
        """Register a data principal and return it with its generated ID."""

    @abstractmethod
    def add_purpose(self, purpose_name: str, description: str = "") -> ProcessingPurpose:
        """Register a processing purpose."""

    @abstractmethod
    def add_category(self, category_name: str, sensitivity: str = "Medium") -> DataCategory:
        """Register a data category."""

    @abstractmethod
    def link_purpose_category(self, purpose_id: int, category_id: int) -> PurposeDataCategory:
        """Link a purpose to a data category (junction table)."""

    @abstractmethod
    def set_retention_policy(
        self,
        category_id: int,
        retention_days: int,
        legal_hold: bool = False,
        legal_basis: str = "",
    ) -> RetentionPolicy:
        """Create or replace the retention policy for a category."""

    @abstractmethod
    def get_principal(self, principal_id: int) -> DataPrincipal:
        """Return one principal or raise ``RecordNotFoundException``."""

    @abstractmethod
    def get_purpose(self, purpose_id: int) -> ProcessingPurpose:
        """Return one purpose or raise ``RecordNotFoundException``."""

    @abstractmethod
    def get_category(self, category_id: int) -> DataCategory:
        """Return one category or raise ``RecordNotFoundException``."""

    @abstractmethod
    def list_principals(self) -> list[DataPrincipal]:
        """Return every registered principal."""

    @abstractmethod
    def list_purposes(self) -> list[ProcessingPurpose]:
        """Return every registered purpose."""

    @abstractmethod
    def list_categories(self) -> list[DataCategory]:
        """Return every registered category."""

    @abstractmethod
    def list_purpose_categories(self) -> list[PurposeDataCategory]:
        """Return every purpose-to-category link."""

    @abstractmethod
    def list_retention_policies(self) -> list[RetentionPolicy]:
        """Return every retention policy."""

    # ------------------------------------------------------------------ FR2
    @abstractmethod
    def capture_consent(
        self,
        principal_id: int,
        purpose_id: int,
        consent_date: date | None = None,
        expiry_date: date | None = None,
    ) -> ConsentRecord:
        """Record (or reactivate) consent for one principal and purpose."""

    @abstractmethod
    def withdraw_consent(self, principal_id: int, purpose_id: int) -> ConsentRecord:
        """Withdraw consent immediately (BR2)."""

    @abstractmethod
    def get_consent(self, principal_id: int, purpose_id: int) -> ConsentRecord:
        """Return the consent for a pair or raise ``RecordNotFoundException``."""

    @abstractmethod
    def list_consents(self, principal_id: int | None = None) -> list[ConsentRecord]:
        """Return every consent record, optionally filtered by principal."""

    # ------------------------------------------------------------------ FR3
    @abstractmethod
    def check_processing_permitted(
        self,
        principal_id: int,
        purpose_id: int,
        as_of: date | None = None,
    ) -> ConsentRecord:
        """Return the consent when processing is allowed, else raise (BR1/BR2)."""

    # ------------------------------------------------------------------ FR4
    @abstractmethod
    def raise_request(
        self,
        principal_id: int,
        request_type: str,
        request_date: date | None = None,
        reason: str = "",
    ) -> RightsRequest:
        """Raise an access or erasure request; due date is request date + 30 days."""

    @abstractmethod
    def update_request_status(
        self,
        request_id: int,
        new_status: str,
        reason: str | None = None,
        as_of: date | None = None,
    ) -> RightsRequest:
        """Apply a workflow transition, enforcing BR3 and BR4."""

    @abstractmethod
    def process_erasure(self, request_id: int, as_of: date | None = None) -> RightsRequest:
        """Run the erasure decision flow for an erasure request (BR4)."""

    @abstractmethod
    def escalate_overdue_requests(self, as_of: date | None = None) -> list[RightsRequest]:
        """Mark overdue open requests as Escalated (BR3)."""

    @abstractmethod
    def get_request(self, request_id: int) -> RightsRequest:
        """Return one request or raise ``RecordNotFoundException``."""

    @abstractmethod
    def list_requests(self, principal_id: int | None = None) -> list[RightsRequest]:
        """Return all requests, optionally filtered by principal."""

    # ------------------------------------------------------------------ FR5
    @abstractmethod
    def find_records_past_retention(
        self,
        category_id: int | None = None,
        as_of: date | None = None,
    ) -> list[RetentionRecordRow]:
        """Return records whose computed retention end date is before ``as_of``."""

    # ------------------------------------------------------------------ R1-R3
    @abstractmethod
    def consent_rate_per_purpose(self, as_of: date | None = None) -> list[ConsentRateRow]:
        """Report R1: active consents / total consent records per purpose."""

    @abstractmethod
    def requests_completed_on_time(self) -> RequestDeadlineSummary:
        """Report R2: completed requests against all requests."""

    @abstractmethod
    def records_past_retention(
        self,
        as_of: date | None = None,
        category_id: int | None = None,
    ) -> list[RetentionRecordRow]:
        """Report R3: same data as FR5, used by the report menu."""

    # ------------------------------------------------------------- utilities
    @abstractmethod
    def refresh_expired_consents(self, as_of: date | None = None) -> int:
        """Mark Active consents whose expiry date has passed as Expired."""

    @abstractmethod
    def close(self) -> None:
        """Release database resources."""
