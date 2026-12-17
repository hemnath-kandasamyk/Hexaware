"""In-memory implementation of the privacy service.

Used by the unit tests and by the console application's offline demo mode. It
enforces exactly the same business rules as the SQL Server implementation.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date, timedelta
from typing import Callable

from dao.privacy_service import PrivacyService
from dao.rules import (
    calculate_days_overdue,
    calculate_due_date,
    calculate_retention_end,
    ensure_consent_valid,
    percentage,
    validate_transition,
)
from entity.consent_record import ConsentRecord
from entity.data_category import DataCategory
from entity.data_principal import DataPrincipal
from entity.processing_purpose import ProcessingPurpose
from entity.purpose_data_category import PurposeDataCategory
from entity.report_rows import ConsentRateRow, RequestDeadlineSummary, RetentionRecordRow
from entity.retention_policy import RetentionPolicy
from entity.rights_request import RightsRequest
from exception.consent_not_valid_exception import ConsentNotValidException
from exception.consent_withdrawn_exception import ConsentWithdrawnException
from exception.duplicate_record_exception import DuplicateRecordException
from exception.erasure_refused_exception import ErasureRefusedException
from exception.invalid_data_exception import InvalidDataException
from exception.record_not_found_exception import RecordNotFoundException
from exception.request_overdue_exception import RequestOverdueException
from util.validators import (
    parse_date,
    parse_positive_int,
    require_optional_text,
    require_text,
    validate_choice,
    validate_date_order,
    validate_email,
)


class InMemoryPrivacyServiceImpl(PrivacyService):
    """Dictionary-backed service with seeded sample data."""

    def __init__(
        self,
        with_sample_data: bool = True,
        today_provider: Callable[[], date] | None = None,
        activity_log=None,
        performer: str = "privacy.officer",
    ) -> None:
        self._principals: dict[int, DataPrincipal] = {}
        self._purposes: dict[int, ProcessingPurpose] = {}
        self._categories: dict[int, DataCategory] = {}
        self._links: set[tuple[int, int]] = set()
        self._consents: dict[int, ConsentRecord] = {}
        self._consent_index: dict[tuple[int, int], int] = {}
        self._requests: dict[int, RightsRequest] = {}
        self._policies: dict[int, RetentionPolicy] = {}
        self._policy_by_category: dict[int, int] = {}
        self._next_principal = 1
        self._next_purpose = 1
        self._next_category = 1
        self._next_consent = 1
        self._next_request = 1
        self._next_policy = 1
        self._today_provider = today_provider or date.today
        self._activity_log = activity_log
        self._performer = performer
        if with_sample_data:
            self._seed()

    # ------------------------------------------------------------- utilities
    def _today(self) -> date:
        value = self._today_provider()
        return value.date() if hasattr(value, "date") else value

    def _as_of(self, value: date | None) -> date:
        return value or self._today()

    @staticmethod
    def _checked(func, *args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as exc:
            raise InvalidDataException(str(exc)) from exc

    def _log(self, operation: str, record_id: int | None, details: dict | None = None) -> None:
        if self._activity_log is None:
            return
        try:
            self._activity_log.record(
                operation=operation,
                record_id=record_id,
                performed_by=self._performer,
                details=details or {},
            )
        except Exception:
            pass  # the activity log must never break a business operation

    # ------------------------------------------------------------- FR1 master
    def add_principal(
        self,
        full_name: str,
        email: str,
        phone: str = "",
        registered_on: date | None = None,
    ) -> DataPrincipal:
        name = self._checked(require_text, full_name, "Full name", 120)
        address = self._checked(validate_email, email)
        phone_value = self._checked(require_optional_text, phone, "Phone", 20)
        if any(p.email.lower() == address for p in self._principals.values()):
            raise DuplicateRecordException(f"A principal with e-mail '{address}' already exists.")
        principal = DataPrincipal(
            self._next_principal,
            name,
            address,
            phone_value,
            self._checked(parse_date, registered_on, "Registered on", self._today()),
        )
        self._principals[principal.principal_id] = principal
        self._next_principal += 1
        self._log("REGISTER_PRINCIPAL", principal.principal_id, {"email": address})
        return deepcopy(principal)

    def add_purpose(self, purpose_name: str, description: str = "") -> ProcessingPurpose:
        name = self._checked(require_text, purpose_name, "Purpose name", 120)
        description_value = self._checked(require_optional_text, description, "Description", 400)
        if any(p.purpose_name.lower() == name.lower() for p in self._purposes.values()):
            raise DuplicateRecordException(f"A purpose named '{name}' already exists.")
        purpose = ProcessingPurpose(self._next_purpose, name, description_value)
        self._purposes[purpose.purpose_id] = purpose
        self._next_purpose += 1
        self._log("REGISTER_PURPOSE", purpose.purpose_id, {"purpose_name": name})
        return deepcopy(purpose)

    def add_category(self, category_name: str, sensitivity: str = "Medium") -> DataCategory:
        name = self._checked(require_text, category_name, "Category name", 120)
        level = self._checked(
            validate_choice, sensitivity, DataCategory.SENSITIVITY_LEVELS, "Sensitivity"
        )
        if any(c.category_name.lower() == name.lower() for c in self._categories.values()):
            raise DuplicateRecordException(f"A category named '{name}' already exists.")
        category = DataCategory(self._next_category, name, level)
        self._categories[category.category_id] = category
        self._next_category += 1
        self._log("REGISTER_CATEGORY", category.category_id, {"category_name": name})
        return deepcopy(category)

    def link_purpose_category(self, purpose_id: int, category_id: int) -> PurposeDataCategory:
        self._ensure_purpose(purpose_id)
        self._ensure_category(category_id)
        key = (purpose_id, category_id)
        if key in self._links:
            raise DuplicateRecordException(
                f"Purpose {purpose_id} is already linked to category {category_id}."
            )
        self._links.add(key)
        self._log(
            "LINK_PURPOSE_CATEGORY",
            purpose_id,
            {"purpose_id": purpose_id, "category_id": category_id},
        )
        return PurposeDataCategory(purpose_id, category_id)

    def set_retention_policy(
        self,
        category_id: int,
        retention_days: int,
        legal_hold: bool = False,
        legal_basis: str = "",
    ) -> RetentionPolicy:
        self._ensure_category(category_id)
        days = self._checked(parse_positive_int, retention_days, "Retention days")
        basis = self._checked(require_optional_text, legal_basis, "Legal basis", 200)
        existing_id = self._policy_by_category.get(category_id)
        if existing_id is not None:
            policy = self._policies[existing_id]
            policy.retention_days = days
            policy.legal_hold = bool(legal_hold)
            policy.legal_basis = basis
        else:
            policy = RetentionPolicy(
                self._next_policy, category_id, days, bool(legal_hold), basis
            )
            self._policies[policy.policy_id] = policy
            self._policy_by_category[category_id] = policy.policy_id
            self._next_policy += 1
        self._log(
            "SET_RETENTION_POLICY",
            policy.policy_id,
            {
                "category_id": category_id,
                "retention_days": days,
                "legal_hold": bool(legal_hold),
            },
        )
        return deepcopy(policy)

    def get_principal(self, principal_id: int) -> DataPrincipal:
        return deepcopy(self._ensure_principal(principal_id))

    def get_purpose(self, purpose_id: int) -> ProcessingPurpose:
        return deepcopy(self._ensure_purpose(purpose_id))

    def get_category(self, category_id: int) -> DataCategory:
        return deepcopy(self._ensure_category(category_id))

    def list_principals(self) -> list[DataPrincipal]:
        return [deepcopy(self._principals[key]) for key in sorted(self._principals)]

    def list_purposes(self) -> list[ProcessingPurpose]:
        return [deepcopy(self._purposes[key]) for key in sorted(self._purposes)]

    def list_categories(self) -> list[DataCategory]:
        return [deepcopy(self._categories[key]) for key in sorted(self._categories)]

    def list_purpose_categories(self) -> list[PurposeDataCategory]:
        return [PurposeDataCategory(p, c) for p, c in sorted(self._links)]

    def list_retention_policies(self) -> list[RetentionPolicy]:
        return [deepcopy(self._policies[key]) for key in sorted(self._policies)]

    # ------------------------------------------------------------- FR2 consent
    def capture_consent(
        self,
        principal_id: int,
        purpose_id: int,
        consent_date: date | None = None,
        expiry_date: date | None = None,
    ) -> ConsentRecord:
        self._ensure_principal(principal_id)
        self._ensure_purpose(purpose_id)
        captured = self._checked(
            parse_date, consent_date, "Consent date", self._today()
        )
        expiry = self._checked(
            parse_date, expiry_date, "Expiry date", None, True
        )
        self._checked(
            validate_date_order, captured, expiry, "Consent date", "Expiry date"
        )
        existing_id = self._consent_index.get((principal_id, purpose_id))
        if existing_id is not None:
            consent = self._consents[existing_id]
            consent.consent_date = captured
            consent.expiry_date = expiry
            consent.status = ConsentRecord.STATUS_ACTIVE
            consent.withdrawn_on = None
            operation = "REACTIVATE_CONSENT"
        else:
            consent = ConsentRecord(
                self._next_consent,
                principal_id,
                purpose_id,
                captured,
                expiry,
                ConsentRecord.STATUS_ACTIVE,
                None,
            )
            self._consents[consent.consent_id] = consent
            self._consent_index[(principal_id, purpose_id)] = consent.consent_id
            self._next_consent += 1
            operation = "CAPTURE_CONSENT"
        self._log(
            operation,
            consent.consent_id,
            {
                "principal_id": principal_id,
                "purpose_id": purpose_id,
                "purpose": self._purposes[purpose_id].purpose_name,
                "expiry_date": expiry.isoformat() if expiry else None,
            },
        )
        return deepcopy(consent)

    def withdraw_consent(self, principal_id: int, purpose_id: int) -> ConsentRecord:
        self._ensure_principal(principal_id)
        self._ensure_purpose(purpose_id)
        consent = self._find_consent(principal_id, purpose_id)
        if consent is None:
            raise RecordNotFoundException(
                f"No consent record exists for principal {principal_id} and purpose {purpose_id}.",
                entity="ConsentRecord",
                record_id=None,
            )
        if consent.status == ConsentRecord.STATUS_WITHDRAWN:
            withdrawn = consent.withdrawn_on.isoformat() if consent.withdrawn_on else "an earlier date"
            raise ConsentWithdrawnException(
                f"Consent for principal {principal_id} and purpose {purpose_id} was already "
                f"withdrawn on {withdrawn}."
            )
        if consent.status == ConsentRecord.STATUS_EXPIRED or (
            consent.expiry_date is not None and consent.expiry_date < self._today()
        ):
            raise ConsentNotValidException(
                f"Consent for principal {principal_id} and purpose {purpose_id} has expired "
                "and cannot be withdrawn."
            )
        consent.status = ConsentRecord.STATUS_WITHDRAWN
        consent.withdrawn_on = self._today()
        self._log(
            "WITHDRAW_CONSENT",
            consent.consent_id,
            {
                "principal_id": principal_id,
                "purpose_id": purpose_id,
                "purpose": self._purposes[purpose_id].purpose_name,
                "withdrawn_on": consent.withdrawn_on.isoformat(),
            },
        )
        return deepcopy(consent)

    def get_consent(self, principal_id: int, purpose_id: int) -> ConsentRecord:
        self._ensure_principal(principal_id)
        self._ensure_purpose(purpose_id)
        consent = self._find_consent(principal_id, purpose_id)
        if consent is None:
            raise RecordNotFoundException(
                f"No consent record exists for principal {principal_id} and purpose {purpose_id}.",
                entity="ConsentRecord",
            )
        return deepcopy(consent)

    def list_consents(self, principal_id: int | None = None) -> list[ConsentRecord]:
        if principal_id is not None:
            self._ensure_principal(principal_id)
        return [
            deepcopy(self._consents[key])
            for key in sorted(self._consents)
            if principal_id is None or self._consents[key].principal_id == principal_id
        ]

    # ------------------------------------------------------------- FR3 check
    def check_processing_permitted(
        self,
        principal_id: int,
        purpose_id: int,
        as_of: date | None = None,
    ) -> ConsentRecord:
        self._ensure_principal(principal_id)
        purpose = self._ensure_purpose(purpose_id)
        moment = self._as_of(as_of)
        consent = self._find_consent(principal_id, purpose_id)
        if (
            consent is not None
            and consent.status == ConsentRecord.STATUS_ACTIVE
            and consent.expiry_date is not None
            and consent.expiry_date < moment
        ):
            consent.status = ConsentRecord.STATUS_EXPIRED
        try:
            ensure_consent_valid(consent, principal_id, purpose_id, moment)
        except (ConsentNotValidException, ConsentWithdrawnException) as exc:
            self._log(
                "PROCESSING_REFUSED",
                consent.consent_id if consent else None,
                {
                    "principal_id": principal_id,
                    "purpose_id": purpose_id,
                    "purpose": purpose.purpose_name,
                    "reason": str(exc),
                },
            )
            raise
        self._log(
            "PROCESSING_PERMITTED",
            consent.consent_id,
            {
                "principal_id": principal_id,
                "purpose_id": purpose_id,
                "purpose": purpose.purpose_name,
            },
        )
        return deepcopy(consent)

    # ------------------------------------------------------------- FR4 requests
    def raise_request(
        self,
        principal_id: int,
        request_type: str,
        request_date: date | None = None,
        reason: str = "",
    ) -> RightsRequest:
        self._ensure_principal(principal_id)
        kind = self._checked(
            validate_choice, request_type, RightsRequest.TYPES, "Request type"
        )
        raised_on = self._checked(
            parse_date, request_date, "Request date", self._today()
        )
        reason_value = self._checked(require_optional_text, reason, "Reason", 500)
        request = RightsRequest(
            request_id=self._next_request,
            principal_id=principal_id,
            request_type=kind,
            request_date=raised_on,
            due_date=calculate_due_date(raised_on),
            status=RightsRequest.STATUS_RECEIVED,
            completed_on=None,
            reason=reason_value,
        )
        self._requests[request.request_id] = request
        self._next_request += 1
        self._log(
            "RAISE_REQUEST",
            request.request_id,
            {
                "principal_id": principal_id,
                "request_type": kind,
                "due_date": request.due_date.isoformat(),
            },
        )
        return deepcopy(request)

    def update_request_status(
        self,
        request_id: int,
        new_status: str,
        reason: str | None = None,
        as_of: date | None = None,
    ) -> RightsRequest:
        target = self._checked(
            validate_choice, new_status, RightsRequest.STATUSES, "Request status"
        )
        request = self._ensure_request(request_id)
        validate_transition(request.status, target)
        moment = self._as_of(as_of)
        if (
            target in (RightsRequest.STATUS_IN_PROGRESS, RightsRequest.STATUS_COMPLETED)
            and request.status != RightsRequest.STATUS_ESCALATED
            and moment > request.due_date
        ):
            raise RequestOverdueException(
                f"Request {request_id} was due on {request.due_date.isoformat()} and is "
                "overdue. Escalate it first, then complete it late (BR3).",
                request_id=request_id,
                due_date=request.due_date,
            )
        if target == RightsRequest.STATUS_COMPLETED and request.request_type == RightsRequest.TYPE_ERASURE:
            self._perform_erasure(request, moment, reason)
            return deepcopy(request)

        request.status = target
        if target in (RightsRequest.STATUS_COMPLETED, RightsRequest.STATUS_REJECTED):
            request.completed_on = moment
        if target == RightsRequest.STATUS_REJECTED:
            request.reason = (
                self._checked(require_optional_text, reason, "Reason", 500)
                or "Request rejected by the privacy officer."
            )
        elif reason:
            request.reason = self._checked(require_optional_text, reason, "Reason", 500)
        self._log(
            "UPDATE_REQUEST_STATUS",
            request_id,
            {
                "new_status": target,
                "request_type": request.request_type,
                "reason": request.reason,
            },
        )
        return deepcopy(request)

    def process_erasure(self, request_id: int, as_of: date | None = None) -> RightsRequest:
        request = self._ensure_request(request_id)
        if request.request_type != RightsRequest.TYPE_ERASURE:
            raise InvalidDataException(
                f"Request {request_id} is an access request; BR4 erasure checks do not apply."
            )
        if request.status in RightsRequest.FINAL_STATUSES:
            raise InvalidDataException(
                f"Request {request_id} is already {request.status}; it cannot be processed again."
            )
        if request.status == RightsRequest.STATUS_RECEIVED:
            request.status = RightsRequest.STATUS_IN_PROGRESS
        self._perform_erasure(request, self._as_of(as_of), None)
        return deepcopy(request)

    def escalate_overdue_requests(self, as_of: date | None = None) -> list[RightsRequest]:
        moment = self._as_of(as_of)
        escalated: list[RightsRequest] = []
        for request in self._requests.values():
            if request.status in (
                RightsRequest.STATUS_RECEIVED,
                RightsRequest.STATUS_IN_PROGRESS,
            ) and request.due_date < moment:
                request.status = RightsRequest.STATUS_ESCALATED
                request.reason = (
                    f"Auto-escalated: 30-day deadline expired on {request.due_date.isoformat()}."
                )
                escalated.append(deepcopy(request))
                self._log(
                    "ESCALATE_REQUEST",
                    request.request_id,
                    {"due_date": request.due_date.isoformat()},
                )
        return sorted(escalated, key=lambda item: item.request_id)

    def get_request(self, request_id: int) -> RightsRequest:
        return deepcopy(self._ensure_request(request_id))

    def list_requests(self, principal_id: int | None = None) -> list[RightsRequest]:
        if principal_id is not None:
            self._ensure_principal(principal_id)
        return [
            deepcopy(self._requests[key])
            for key in sorted(self._requests)
            if principal_id is None or self._requests[key].principal_id == principal_id
        ]

    # ------------------------------------------------------------- FR5 retention
    def find_records_past_retention(
        self,
        category_id: int | None = None,
        as_of: date | None = None,
    ) -> list[RetentionRecordRow]:
        if category_id is not None:
            self._ensure_category(category_id)
        moment = self._as_of(as_of)
        rows: list[RetentionRecordRow] = []
        for consent in self._consents.values():
            principal = self._principals.get(consent.principal_id)
            purpose = self._purposes.get(consent.purpose_id)
            if principal is None or purpose is None or consent.consent_date is None:
                continue
            for linked_purpose, linked_category in sorted(self._links):
                if linked_purpose != consent.purpose_id:
                    continue
                if category_id is not None and linked_category != category_id:
                    continue
                policy_id = self._policy_by_category.get(linked_category)
                if policy_id is None:
                    continue
                policy = self._policies[policy_id]
                end_date = calculate_retention_end(
                    consent.consent_date, policy.retention_days
                )
                if end_date < moment:
                    rows.append(
                        RetentionRecordRow(
                            principal_id=principal.principal_id,
                            principal_name=principal.full_name,
                            category_name=self._categories[linked_category].category_name,
                            purpose_name=purpose.purpose_name,
                            consent_date=consent.consent_date,
                            retention_days=policy.retention_days,
                            retention_end_date=end_date,
                            days_overdue=calculate_days_overdue(end_date, moment),
                        )
                    )
        rows.sort(key=lambda row: (-row.days_overdue, row.principal_id, row.category_name))
        return rows

    # ------------------------------------------------------------- R1-R3
    def consent_rate_per_purpose(self, as_of: date | None = None) -> list[ConsentRateRow]:
        moment = self._as_of(as_of)
        rows: list[ConsentRateRow] = []
        for purpose_id in sorted(self._purposes):
            purpose = self._purposes[purpose_id]
            records = [c for c in self._consents.values() if c.purpose_id == purpose_id]
            active = sum(
                1
                for c in records
                if c.status == ConsentRecord.STATUS_ACTIVE
                and (c.expiry_date is None or c.expiry_date >= moment)
            )
            rows.append(
                ConsentRateRow(
                    purpose_id,
                    purpose.purpose_name,
                    len(records),
                    active,
                    percentage(active, len(records)),
                )
            )
        return rows

    def requests_completed_on_time(self) -> RequestDeadlineSummary:
        requests = list(self._requests.values())
        completed = [r for r in requests if r.status == RightsRequest.STATUS_COMPLETED]
        on_time = [
            r
            for r in completed
            if r.completed_on is not None
            and r.due_date is not None
            and r.completed_on <= r.due_date
        ]
        return RequestDeadlineSummary(
            len(requests), len(completed), len(on_time), percentage(len(on_time), len(requests))
        )

    def records_past_retention(
        self,
        as_of: date | None = None,
        category_id: int | None = None,
    ) -> list[RetentionRecordRow]:
        return self.find_records_past_retention(category_id=category_id, as_of=as_of)

    # ------------------------------------------------------------- utilities
    def refresh_expired_consents(self, as_of: date | None = None) -> int:
        moment = self._as_of(as_of)
        count = 0
        for consent in self._consents.values():
            if (
                consent.status == ConsentRecord.STATUS_ACTIVE
                and consent.expiry_date is not None
                and consent.expiry_date < moment
            ):
                consent.status = ConsentRecord.STATUS_EXPIRED
                count += 1
        if count:
            self._log("EXPIRE_CONSENTS", None, {"count": count})
        return count

    def close(self) -> None:
        return None

    # ------------------------------------------------------------- internals
    def _ensure_principal(self, principal_id: int) -> DataPrincipal:
        principal = self._principals.get(principal_id)
        if principal is None:
            raise RecordNotFoundException(
                f"Data principal with ID {principal_id} was not found.",
                entity="DataPrincipal",
                record_id=principal_id,
            )
        return principal

    def _ensure_purpose(self, purpose_id: int) -> ProcessingPurpose:
        purpose = self._purposes.get(purpose_id)
        if purpose is None:
            raise RecordNotFoundException(
                f"Processing purpose with ID {purpose_id} was not found.",
                entity="ProcessingPurpose",
                record_id=purpose_id,
            )
        return purpose

    def _ensure_category(self, category_id: int) -> DataCategory:
        category = self._categories.get(category_id)
        if category is None:
            raise RecordNotFoundException(
                f"Data category with ID {category_id} was not found.",
                entity="DataCategory",
                record_id=category_id,
            )
        return category

    def _ensure_request(self, request_id: int) -> RightsRequest:
        request = self._requests.get(request_id)
        if request is None:
            raise RecordNotFoundException(
                f"Rights request with ID {request_id} was not found.",
                entity="RightsRequest",
                record_id=request_id,
            )
        return request

    def _find_consent(self, principal_id: int, purpose_id: int) -> ConsentRecord | None:
        consent_id = self._consent_index.get((principal_id, purpose_id))
        return self._consents.get(consent_id) if consent_id is not None else None

    def _legal_hold(
        self, principal_id: int
    ) -> tuple[RetentionPolicy, DataCategory] | None:
        """Return the first legal-hold policy touching this principal's data."""
        for consent in sorted(self._consents.values(), key=lambda c: c.consent_id):
            if consent.principal_id != principal_id:
                continue
            for linked_purpose, linked_category in sorted(self._links):
                if linked_purpose != consent.purpose_id:
                    continue
                policy_id = self._policy_by_category.get(linked_category)
                if policy_id is None:
                    continue
                policy = self._policies[policy_id]
                if policy.legal_hold:
                    return policy, self._categories[linked_category]
        return None

    def _perform_erasure(
        self,
        request: RightsRequest,
        moment: date,
        reason: str | None,
    ) -> None:
        hold = self._legal_hold(request.principal_id)
        if hold is not None:
            policy, category = hold
            basis = policy.legal_basis or "legal obligation"
            refusal = (
                f"Erasure refused: a legal retention period applies to "
                f"'{category.category_name}' ({basis})."
            )
            request.status = RightsRequest.STATUS_REJECTED
            request.completed_on = moment
            request.reason = refusal
            self._log(
                "ERASURE_REFUSED",
                request.request_id,
                {
                    "principal_id": request.principal_id,
                    "category": category.category_name,
                    "legal_basis": basis,
                    "reason": refusal,
                },
            )
            raise ErasureRefusedException(
                refusal, category_name=category.category_name, legal_basis=basis
            )

        principal = self._ensure_principal(request.principal_id)
        principal.full_name = f"ANONYMISED PRINCIPAL {principal.principal_id}"
        principal.email = f"anonymised.{principal.principal_id}@example.invalid"
        principal.phone = ""
        for consent in self._consents.values():
            if consent.principal_id == principal.principal_id:
                consent.status = ConsentRecord.STATUS_WITHDRAWN
                consent.withdrawn_on = moment
        request.status = RightsRequest.STATUS_COMPLETED
        request.completed_on = moment
        request.reason = (
            self._checked(require_optional_text, reason, "Reason", 500)
            or "Erasure completed: personal identifiers anonymised and consents withdrawn."
        )
        self._log(
            "ERASE_DATA",
            request.request_id,
            {"principal_id": principal.principal_id, "completed_on": moment.isoformat()},
        )

    # ------------------------------------------------------------- sample data
    def _seed(self) -> None:
        today = self._today()

        def day(offset: int) -> date:
            return today + timedelta(days=offset)

        saved_log, self._activity_log = self._activity_log, None
        try:
            self.add_principal("Aarav Sharma", "aarav.sharma@example.com", "+91-9876543210", day(-400))
            self.add_principal("Diya Patel", "diya.patel@example.com", "+91-9876543211", day(-350))
            self.add_principal("Rohan Mehta", "rohan.mehta@example.com", "+91-9876543212", day(-300))
            self.add_principal("Ananya Iyer", "ananya.iyer@example.com", "+91-9876543213", day(-250))
            self.add_principal("Kabir Singh", "kabir.singh@example.com", "+91-9876543214", day(-200))

            self.add_purpose("Marketing Communications", "Promotional e-mail, SMS and offers.")
            self.add_purpose("Account Administration", "Registration, billing and service notices.")
            self.add_purpose("Analytics and Research", "Product usage measurement and research.")
            self.add_purpose("Payment Processing", "Card and invoice processing.")
            self.add_purpose("Healthcare Records", "Treatment history and care coordination.")

            self.add_category("Contact Details", "Low")
            self.add_category("Financial Data", "High")
            self.add_category("Health Information", "High")
            self.add_category("Usage Analytics", "Low")
            self.add_category("Identity Documents", "Medium")

            for purpose_id, category_id in (
                (1, 1), (1, 4), (2, 1), (2, 5), (3, 4),
                (3, 1), (4, 2), (4, 5), (5, 3), (5, 5),
            ):
                self.link_purpose_category(purpose_id, category_id)

            self.set_retention_policy(1, 730, True, "Income Tax Act, 1961 - record retention")
            self.set_retention_policy(2, 2555, True, "Companies Act, 2013 - financial records")
            self.set_retention_policy(3, 3650, True, "Medical records retention requirement")
            self.set_retention_policy(4, 180, False, "Internal analytics minimisation policy")
            self.set_retention_policy(5, 1825, True, "Identity verification record retention")

            consent_seed = [
                (1, 1, -100, 265, "Active", 0),
                (1, 2, -120, 245, "Active", 0),
                (1, 3, -90, 275, "Active", 0),
                (1, 4, -130, 235, "Withdrawn", -10),
                (2, 1, -80, 285, "Active", 0),
                (2, 2, -60, 305, "Active", 0),
                (2, 5, -60, 305, "Active", 0),
                (3, 1, -150, 215, "Withdrawn", -30),
                (3, 3, -70, 295, "Active", 0),
                (3, 4, -70, 295, "Active", 0),
                (4, 2, -200, 165, "Active", 0),
                (4, 4, -210, 155, "Withdrawn", -60),
                (4, 1, -50, 315, "Active", 0),
                (5, 3, -500, -135, "Expired", 0),
                (5, 1, -40, 325, "Active", 0),
                (5, 2, -100, 265, "Active", 0),
                (1, 5, -110, 255, "Active", 0),
                (2, 4, -45, 320, "Active", 0),
                (4, 3, -400, -40, "Expired", 0),
                (3, 2, -800, -600, "Expired", 0),
            ]
            for principal_id, purpose_id, consent_offset, expiry_offset, status, withdrawn_offset in consent_seed:
                saved = self.capture_consent(
                    principal_id, purpose_id, day(consent_offset), day(expiry_offset)
                )
                record = self._consents[saved.consent_id]
                record.status = status
                if status == "Withdrawn":
                    record.withdrawn_on = day(withdrawn_offset)

            request_seed = [
                (1, "Access", -5, "Received", None, ""),
                (2, "Erasure", -40, "Received", None, ""),
                (3, "Access", -50, "Completed", -30, ""),
                (4, "Erasure", -35, "Rejected", -20,
                 "Erasure refused: legal retention applies to Financial Data (Companies Act, 2013)."),
                (5, "Access", -60, "Completed", -10, ""),
                (1, "Erasure", -10, "InProgress", None, ""),
                (2, "Access", -2, "Received", None, ""),
                (3, "Erasure", -100, "Rejected", -90,
                 "Erasure refused: legal retention applies to Health Information."),
            ]
            for principal_id, request_type, request_offset, status, completed_offset, reason in request_seed:
                saved = self.raise_request(principal_id, request_type, day(request_offset))
                record = self._requests[saved.request_id]
                record.status = status
                if completed_offset is not None:
                    record.completed_on = day(completed_offset)
                record.reason = reason
        finally:
            self._activity_log = saved_log
