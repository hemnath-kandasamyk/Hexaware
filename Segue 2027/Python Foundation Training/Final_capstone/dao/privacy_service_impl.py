"""SQL Server implementation of the privacy service.

All SQL is parameterised. Multi-table operations run inside a transaction with
explicit commit/rollback. Business rules BR1-BR4 are enforced here.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from dao.privacy_service import PrivacyService
from dao.rules import (
    calculate_days_overdue,
    calculate_due_date,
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
from exception.privacy_exception import PrivacyException
from exception.record_not_found_exception import RecordNotFoundException
from exception.request_overdue_exception import RequestOverdueException
from util.db_connection import DatabaseConnection
from util.property_reader import PropertyReader
from util.validators import (
    parse_date,
    parse_positive_int,
    require_optional_text,
    require_text,
    validate_choice,
    validate_date_order,
    validate_email,
)

_PRINCIPAL_COLUMNS = "principal_id, full_name, email, phone, registered_on"
_PURPOSE_COLUMNS = "purpose_id, purpose_name, description"
_CATEGORY_COLUMNS = "category_id, category_name, sensitivity"
_CONSENT_COLUMNS = (
    "consent_id, principal_id, purpose_id, consent_date, expiry_date, status, withdrawn_on"
)
_REQUEST_COLUMNS = (
    "request_id, principal_id, request_type, request_date, due_date, status, "
    "completed_on, reason"
)
_POLICY_COLUMNS = "policy_id, category_id, retention_days, legal_hold, legal_basis"


class PrivacyServiceImpl(PrivacyService):
    """Service backed by Microsoft SQL Server (T-SQL via pyodbc)."""

    _shared_connection = None

    def __init__(
        self,
        settings: PropertyReader | None = None,
        activity_log=None,
        performer: str = "privacy.officer",
        connection=None,
    ) -> None:
        self._settings = settings or PropertyReader.default()
        self._database = DatabaseConnection(self._settings)
        self._activity_log = activity_log
        self._performer = performer
        self._connection = connection or PrivacyServiceImpl._shared_connection

    # ------------------------------------------------------------- connection
    def _get_connection(self):
        if self._connection is None:
            connection = self._database.connect()
            cursor = connection.cursor()
            cursor.execute("SET NOCOUNT ON")
            cursor.close()
            PrivacyServiceImpl._shared_connection = connection
            self._connection = connection
        return self._connection

    def close(self) -> None:
        if self._connection is not None:
            try:
                self._connection.close()
            finally:
                if PrivacyServiceImpl._shared_connection is self._connection:
                    PrivacyServiceImpl._shared_connection = None
                self._connection = None

    @staticmethod
    def _checked(func, *args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as exc:
            raise InvalidDataException(str(exc)) from exc

    @staticmethod
    def _translate_error(exc: Exception, action: str) -> PrivacyException:
        message = str(exc)
        upper = message.upper()
        if "2627" in message or "2601" in message or "UNIQUE" in upper or "DUPLICATE" in upper:
            return DuplicateRecordException(
                f"A duplicate value was rejected while trying to {action}."
            )
        if "547" in message or "CHECK CONSTRAINT" in upper:
            return InvalidDataException(
                f"The database rejected the data while trying to {action}. Details: {message}"
            )
        return PrivacyException(f"Database error while trying to {action}: {message}")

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
            pass

    # ------------------------------------------------------------- row mapping
    @staticmethod
    def _principal_from_row(row) -> DataPrincipal:
        return DataPrincipal(row[0], row[1], row[2], row[3] or "", row[4])

    @staticmethod
    def _purpose_from_row(row) -> ProcessingPurpose:
        return ProcessingPurpose(row[0], row[1], row[2] or "")

    @staticmethod
    def _category_from_row(row) -> DataCategory:
        return DataCategory(row[0], row[1], row[2])

    @staticmethod
    def _consent_from_row(row) -> ConsentRecord:
        return ConsentRecord(
            row[0], row[1], row[2], row[3], row[4], row[5], row[6]
        )

    @staticmethod
    def _request_from_row(row) -> RightsRequest:
        return RightsRequest(
            row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7] or ""
        )

    @staticmethod
    def _policy_from_row(row) -> RetentionPolicy:
        return RetentionPolicy(row[0], row[1], row[2], bool(row[3]), row[4] or "")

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
        registered = self._checked(parse_date, registered_on, "Registered on", date.today())
        connection = self._get_connection()
        cursor = connection.cursor()
        try:
            cursor.execute("SELECT 1 FROM data_principal WHERE email = ?", address)
            if cursor.fetchone():
                raise DuplicateRecordException(
                    f"A principal with e-mail '{address}' already exists."
                )
            cursor.execute(
                "INSERT INTO data_principal (full_name, email, phone, registered_on) "
                "OUTPUT INSERTED.principal_id VALUES (?, ?, ?, ?)",
                name,
                address,
                phone_value or None,
                registered,
            )
            principal_id = int(cursor.fetchone()[0])
            connection.commit()
        except PrivacyException:
            connection.rollback()
            raise
        except Exception as exc:
            connection.rollback()
            raise self._translate_error(exc, "register the data principal") from exc
        finally:
            cursor.close()
        principal = DataPrincipal(principal_id, name, address, phone_value, registered)
        self._log("REGISTER_PRINCIPAL", principal_id, {"email": address})
        return principal

    def add_purpose(self, purpose_name: str, description: str = "") -> ProcessingPurpose:
        name = self._checked(require_text, purpose_name, "Purpose name", 120)
        details = self._checked(require_optional_text, description, "Description", 400)
        connection = self._get_connection()
        cursor = connection.cursor()
        try:
            cursor.execute(
                "SELECT 1 FROM processing_purpose WHERE purpose_name = ?", name
            )
            if cursor.fetchone():
                raise DuplicateRecordException(f"A purpose named '{name}' already exists.")
            cursor.execute(
                "INSERT INTO processing_purpose (purpose_name, description) "
                "OUTPUT INSERTED.purpose_id VALUES (?, ?)",
                name,
                details or None,
            )
            purpose_id = int(cursor.fetchone()[0])
            connection.commit()
        except PrivacyException:
            connection.rollback()
            raise
        except Exception as exc:
            connection.rollback()
            raise self._translate_error(exc, "register the processing purpose") from exc
        finally:
            cursor.close()
        self._log("REGISTER_PURPOSE", purpose_id, {"purpose_name": name})
        return ProcessingPurpose(purpose_id, name, details)

    def add_category(self, category_name: str, sensitivity: str = "Medium") -> DataCategory:
        name = self._checked(require_text, category_name, "Category name", 120)
        level = self._checked(
            validate_choice, sensitivity, DataCategory.SENSITIVITY_LEVELS, "Sensitivity"
        )
        connection = self._get_connection()
        cursor = connection.cursor()
        try:
            cursor.execute(
                "SELECT 1 FROM data_category WHERE category_name = ?", name
            )
            if cursor.fetchone():
                raise DuplicateRecordException(f"A category named '{name}' already exists.")
            cursor.execute(
                "INSERT INTO data_category (category_name, sensitivity) "
                "OUTPUT INSERTED.category_id VALUES (?, ?)",
                name,
                level,
            )
            category_id = int(cursor.fetchone()[0])
            connection.commit()
        except PrivacyException:
            connection.rollback()
            raise
        except Exception as exc:
            connection.rollback()
            raise self._translate_error(exc, "register the data category") from exc
        finally:
            cursor.close()
        self._log("REGISTER_CATEGORY", category_id, {"category_name": name})
        return DataCategory(category_id, name, level)

    def link_purpose_category(self, purpose_id: int, category_id: int) -> PurposeDataCategory:
        connection = self._get_connection()
        cursor = connection.cursor()
        try:
            self._fetch_purpose(cursor, purpose_id)
            self._fetch_category(cursor, category_id)
            cursor.execute(
                "SELECT 1 FROM purpose_data_category WHERE purpose_id = ? AND category_id = ?",
                purpose_id,
                category_id,
            )
            if cursor.fetchone():
                raise DuplicateRecordException(
                    f"Purpose {purpose_id} is already linked to category {category_id}."
                )
            cursor.execute(
                "INSERT INTO purpose_data_category (purpose_id, category_id) VALUES (?, ?)",
                purpose_id,
                category_id,
            )
            connection.commit()
        except PrivacyException:
            connection.rollback()
            raise
        except Exception as exc:
            connection.rollback()
            raise self._translate_error(exc, "link the purpose and category") from exc
        finally:
            cursor.close()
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
        days = self._checked(parse_positive_int, retention_days, "Retention days")
        basis = self._checked(require_optional_text, legal_basis, "Legal basis", 200)
        connection = self._get_connection()
        cursor = connection.cursor()
        try:
            self._fetch_category(cursor, category_id)
            cursor.execute(
                "SELECT policy_id FROM retention_policy WHERE category_id = ?", category_id
            )
            row = cursor.fetchone()
            if row:
                policy_id = int(row[0])
                cursor.execute(
                    "UPDATE retention_policy SET retention_days = ?, legal_hold = ?, "
                    "legal_basis = ? WHERE policy_id = ?",
                    days,
                    int(bool(legal_hold)),
                    basis or None,
                    policy_id,
                )
            else:
                cursor.execute(
                    "INSERT INTO retention_policy (category_id, retention_days, legal_hold, "
                    "legal_basis) OUTPUT INSERTED.policy_id VALUES (?, ?, ?, ?)",
                    category_id,
                    days,
                    int(bool(legal_hold)),
                    basis or None,
                )
                policy_id = int(cursor.fetchone()[0])
            connection.commit()
        except PrivacyException:
            connection.rollback()
            raise
        except Exception as exc:
            connection.rollback()
            raise self._translate_error(exc, "save the retention policy") from exc
        finally:
            cursor.close()
        self._log(
            "SET_RETENTION_POLICY",
            policy_id,
            {
                "category_id": category_id,
                "retention_days": days,
                "legal_hold": bool(legal_hold),
            },
        )
        return RetentionPolicy(policy_id, category_id, days, bool(legal_hold), basis)

    def get_principal(self, principal_id: int) -> DataPrincipal:
        cursor = self._get_connection().cursor()
        try:
            return self._principal_from_row(self._fetch_principal(cursor, principal_id))
        finally:
            cursor.close()

    def get_purpose(self, purpose_id: int) -> ProcessingPurpose:
        cursor = self._get_connection().cursor()
        try:
            return self._fetch_purpose(cursor, purpose_id)
        finally:
            cursor.close()

    def get_category(self, category_id: int) -> DataCategory:
        cursor = self._get_connection().cursor()
        try:
            return self._fetch_category(cursor, category_id)
        finally:
            cursor.close()

    def list_principals(self) -> list[DataPrincipal]:
        cursor = self._get_connection().cursor()
        try:
            cursor.execute(
                f"SELECT {_PRINCIPAL_COLUMNS} FROM data_principal ORDER BY principal_id"
            )
            return [self._principal_from_row(row) for row in cursor.fetchall()]
        finally:
            cursor.close()

    def list_purposes(self) -> list[ProcessingPurpose]:
        cursor = self._get_connection().cursor()
        try:
            cursor.execute(
                f"SELECT {_PURPOSE_COLUMNS} FROM processing_purpose ORDER BY purpose_id"
            )
            return [self._purpose_from_row(row) for row in cursor.fetchall()]
        finally:
            cursor.close()

    def list_categories(self) -> list[DataCategory]:
        cursor = self._get_connection().cursor()
        try:
            cursor.execute(
                f"SELECT {_CATEGORY_COLUMNS} FROM data_category ORDER BY category_id"
            )
            return [self._category_from_row(row) for row in cursor.fetchall()]
        finally:
            cursor.close()

    def list_purpose_categories(self) -> list[PurposeDataCategory]:
        cursor = self._get_connection().cursor()
        try:
            cursor.execute(
                "SELECT purpose_id, category_id FROM purpose_data_category "
                "ORDER BY purpose_id, category_id"
            )
            return [PurposeDataCategory(row[0], row[1]) for row in cursor.fetchall()]
        finally:
            cursor.close()

    def list_retention_policies(self) -> list[RetentionPolicy]:
        cursor = self._get_connection().cursor()
        try:
            cursor.execute(
                f"SELECT {_POLICY_COLUMNS} FROM retention_policy ORDER BY policy_id"
            )
            return [self._policy_from_row(row) for row in cursor.fetchall()]
        finally:
            cursor.close()

    # ------------------------------------------------------------- FR2 consent
    def capture_consent(
        self,
        principal_id: int,
        purpose_id: int,
        consent_date: date | None = None,
        expiry_date: date | None = None,
    ) -> ConsentRecord:
        captured = self._checked(parse_date, consent_date, "Consent date", date.today())
        expiry = self._checked(parse_date, expiry_date, "Expiry date", None, True)
        self._checked(validate_date_order, captured, expiry, "Consent date", "Expiry date")
        connection = self._get_connection()
        cursor = connection.cursor()
        try:
            self._fetch_principal(cursor, principal_id)
            purpose = self._fetch_purpose(cursor, purpose_id)
            cursor.execute(
                "SELECT consent_id FROM consent_record WHERE principal_id = ? AND purpose_id = ?",
                principal_id,
                purpose_id,
            )
            row = cursor.fetchone()
            if row:
                consent_id = int(row[0])
                cursor.execute(
                    "UPDATE consent_record SET consent_date = ?, expiry_date = ?, "
                    "status = 'Active', withdrawn_on = NULL WHERE consent_id = ?",
                    captured,
                    expiry,
                    consent_id,
                )
                operation = "REACTIVATE_CONSENT"
            else:
                cursor.execute(
                    "INSERT INTO consent_record (principal_id, purpose_id, consent_date, "
                    "expiry_date, status) OUTPUT INSERTED.consent_id VALUES (?, ?, ?, ?, 'Active')",
                    principal_id,
                    purpose_id,
                    captured,
                    expiry,
                )
                consent_id = int(cursor.fetchone()[0])
                operation = "CAPTURE_CONSENT"
            connection.commit()
        except PrivacyException:
            connection.rollback()
            raise
        except Exception as exc:
            connection.rollback()
            raise self._translate_error(exc, "capture consent") from exc
        finally:
            cursor.close()
        self._log(
            operation,
            consent_id,
            {
                "principal_id": principal_id,
                "purpose_id": purpose_id,
                "purpose": purpose.purpose_name,
                "expiry_date": expiry.isoformat() if expiry else None,
            },
        )
        return ConsentRecord(
            consent_id, principal_id, purpose_id, captured, expiry, "Active", None
        )

    def withdraw_consent(self, principal_id: int, purpose_id: int) -> ConsentRecord:
        connection = self._get_connection()
        cursor = connection.cursor()
        try:
            self._fetch_principal(cursor, principal_id)
            purpose = self._fetch_purpose(cursor, purpose_id)
            cursor.execute(
                f"SELECT {_CONSENT_COLUMNS} FROM consent_record WITH (UPDLOCK, ROWLOCK) "
                "WHERE principal_id = ? AND purpose_id = ?",
                principal_id,
                purpose_id,
            )
            row = cursor.fetchone()
            if row is None:
                raise RecordNotFoundException(
                    f"No consent record exists for principal {principal_id} "
                    f"and purpose {purpose_id}.",
                    entity="ConsentRecord",
                )
            consent = self._consent_from_row(row)
            if consent.status == ConsentRecord.STATUS_WITHDRAWN:
                withdrawn = consent.withdrawn_on.isoformat() if consent.withdrawn_on else "an earlier date"
                raise ConsentWithdrawnException(
                    f"Consent for principal {principal_id} and purpose {purpose_id} was "
                    f"already withdrawn on {withdrawn}."
                )
            if consent.status == ConsentRecord.STATUS_EXPIRED or (
                consent.expiry_date is not None and consent.expiry_date < date.today()
            ):
                raise ConsentNotValidException(
                    f"Consent for principal {principal_id} and purpose {purpose_id} has "
                    "expired and cannot be withdrawn."
                )
            withdrawn_at = datetime.now().replace(microsecond=0)
            cursor.execute(
                "UPDATE consent_record SET status = 'Withdrawn', withdrawn_on = ? "
                "WHERE consent_id = ?",
                withdrawn_at,
                consent.consent_id,
            )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            cursor.close()
        consent.status = ConsentRecord.STATUS_WITHDRAWN
        consent.withdrawn_on = withdrawn_at
        self._log(
            "WITHDRAW_CONSENT",
            consent.consent_id,
            {
                "principal_id": principal_id,
                "purpose_id": purpose_id,
                "purpose": purpose.purpose_name,
                "withdrawn_on": withdrawn_at.isoformat(),
            },
        )
        return consent

    def get_consent(self, principal_id: int, purpose_id: int) -> ConsentRecord:
        cursor = self._get_connection().cursor()
        try:
            self._fetch_principal(cursor, principal_id)
            self._fetch_purpose(cursor, purpose_id)
            consent = self._fetch_consent(cursor, principal_id, purpose_id)
            if consent is None:
                raise RecordNotFoundException(
                    f"No consent record exists for principal {principal_id} "
                    f"and purpose {purpose_id}.",
                    entity="ConsentRecord",
                )
            return consent
        finally:
            cursor.close()

    def list_consents(self, principal_id: int | None = None) -> list[ConsentRecord]:
        cursor = self._get_connection().cursor()
        try:
            if principal_id is not None:
                self._fetch_principal(cursor, principal_id)
                cursor.execute(
                    f"SELECT {_CONSENT_COLUMNS} FROM consent_record "
                    "WHERE principal_id = ? ORDER BY consent_id",
                    principal_id,
                )
            else:
                cursor.execute(
                    f"SELECT {_CONSENT_COLUMNS} FROM consent_record ORDER BY consent_id"
                )
            return [self._consent_from_row(row) for row in cursor.fetchall()]
        finally:
            cursor.close()

    # ------------------------------------------------------------- FR3 check
    def check_processing_permitted(
        self,
        principal_id: int,
        purpose_id: int,
        as_of: date | None = None,
    ) -> ConsentRecord:
        moment = as_of or date.today()
        connection = self._get_connection()
        cursor = connection.cursor()
        try:
            self._fetch_principal(cursor, principal_id)
            purpose = self._fetch_purpose(cursor, purpose_id)
            consent = self._fetch_consent(cursor, principal_id, purpose_id)
            try:
                ensure_consent_valid(consent, principal_id, purpose_id, moment)
            except (ConsentNotValidException, ConsentWithdrawnException) as exc:
                connection.rollback()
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
            connection.commit()
        except (ConsentNotValidException, ConsentWithdrawnException):
            raise
        except PrivacyException:
            connection.rollback()
            raise
        except Exception as exc:
            connection.rollback()
            raise self._translate_error(exc, "check processing permission") from exc
        finally:
            cursor.close()
        self._log(
            "PROCESSING_PERMITTED",
            consent.consent_id,
            {
                "principal_id": principal_id,
                "purpose_id": purpose_id,
                "purpose": purpose.purpose_name,
            },
        )
        return consent

    # ------------------------------------------------------------- FR4 requests
    def raise_request(
        self,
        principal_id: int,
        request_type: str,
        request_date: date | None = None,
        reason: str = "",
    ) -> RightsRequest:
        kind = self._checked(validate_choice, request_type, RightsRequest.TYPES, "Request type")
        raised_on = self._checked(parse_date, request_date, "Request date", date.today())
        reason_value = self._checked(require_optional_text, reason, "Reason", 500)
        due = calculate_due_date(raised_on)
        connection = self._get_connection()
        cursor = connection.cursor()
        try:
            self._fetch_principal(cursor, principal_id)
            cursor.execute(
                "INSERT INTO rights_request (principal_id, request_type, request_date, "
                "due_date, status, reason) OUTPUT INSERTED.request_id "
                "VALUES (?, ?, ?, ?, 'Received', ?)",
                principal_id,
                kind,
                raised_on,
                due,
                reason_value or None,
            )
            request_id = int(cursor.fetchone()[0])
            connection.commit()
        except PrivacyException:
            connection.rollback()
            raise
        except Exception as exc:
            connection.rollback()
            raise self._translate_error(exc, "raise the rights request") from exc
        finally:
            cursor.close()
        self._log(
            "RAISE_REQUEST",
            request_id,
            {
                "principal_id": principal_id,
                "request_type": kind,
                "due_date": due.isoformat(),
            },
        )
        return RightsRequest(
            request_id, principal_id, kind, raised_on, due, "Received", None, reason_value
        )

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
        moment = as_of or date.today()
        connection = self._get_connection()
        cursor = connection.cursor()
        erasure_refusal: ErasureRefusedException | None = None
        request = None
        try:
            request = self._fetch_request(cursor, request_id, lock=True)
            validate_transition(request.status, target)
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
                erasure_refusal = self._apply_erasure(
                    cursor, request, moment, reason
                )
            else:
                final_on = moment if target in (
                    RightsRequest.STATUS_COMPLETED,
                    RightsRequest.STATUS_REJECTED,
                ) else None
                resolved_reason = request.reason
                if target == RightsRequest.STATUS_REJECTED:
                    resolved_reason = (
                        self._checked(require_optional_text, reason, "Reason", 500)
                        or "Request rejected by the privacy officer."
                    )
                elif reason:
                    resolved_reason = self._checked(
                        require_optional_text, reason, "Reason", 500
                    )
                cursor.execute(
                    "UPDATE rights_request SET status = ?, completed_on = ?, reason = ? "
                    "WHERE request_id = ?",
                    target,
                    final_on,
                    resolved_reason or None,
                    request_id,
                )
                connection.commit()
                request.status = target
                request.completed_on = final_on
                request.reason = resolved_reason or ""
        except Exception:
            connection.rollback()
            raise
        finally:
            cursor.close()
        if erasure_refusal is not None:
            raise erasure_refusal
        self._log(
            "UPDATE_REQUEST_STATUS",
            request_id,
            {
                "new_status": request.status,
                "request_type": request.request_type,
                "reason": request.reason,
            },
        )
        return request

    def process_erasure(self, request_id: int, as_of: date | None = None) -> RightsRequest:
        moment = as_of or date.today()
        connection = self._get_connection()
        cursor = connection.cursor()
        refusal: ErasureRefusedException | None = None
        try:
            request = self._fetch_request(cursor, request_id, lock=True)
            if request.request_type != RightsRequest.TYPE_ERASURE:
                raise InvalidDataException(
                    f"Request {request_id} is an access request; BR4 erasure checks do not apply."
                )
            if request.status in RightsRequest.FINAL_STATUSES:
                raise InvalidDataException(
                    f"Request {request_id} is already {request.status}; "
                    "it cannot be processed again."
                )
            if request.status == RightsRequest.STATUS_RECEIVED:
                cursor.execute(
                    "UPDATE rights_request SET status = 'InProgress' WHERE request_id = ?",
                    request_id,
                )
                request.status = RightsRequest.STATUS_IN_PROGRESS
            refusal = self._apply_erasure(cursor, request, moment, None)
        except Exception:
            connection.rollback()
            raise
        finally:
            cursor.close()
        if refusal is not None:
            raise refusal
        return request

    def escalate_overdue_requests(self, as_of: date | None = None) -> list[RightsRequest]:
        moment = as_of or date.today()
        connection = self._get_connection()
        cursor = connection.cursor()
        try:
            cursor.execute(
                "UPDATE rights_request SET status = 'Escalated', reason = "
                "CONCAT('Auto-escalated: 30-day deadline expired on ', "
                "CONVERT(varchar(10), due_date, 23), '.') "
                f"OUTPUT INSERTED.{_REQUEST_COLUMNS.replace(', ', ', INSERTED.')} "
                "WHERE status IN ('Received', 'InProgress') AND due_date < ?",
                moment,
            )
            requests = [self._request_from_row(row) for row in cursor.fetchall()]
            connection.commit()
        except PrivacyException:
            connection.rollback()
            raise
        except Exception as exc:
            connection.rollback()
            raise self._translate_error(exc, "escalate overdue requests") from exc
        finally:
            cursor.close()
        for request in requests:
            self._log(
                "ESCALATE_REQUEST",
                request.request_id,
                {"due_date": request.due_date.isoformat() if request.due_date else None},
            )
        return sorted(requests, key=lambda item: item.request_id)

    def get_request(self, request_id: int) -> RightsRequest:
        cursor = self._get_connection().cursor()
        try:
            return self._fetch_request(cursor, request_id)
        finally:
            cursor.close()

    def list_requests(self, principal_id: int | None = None) -> list[RightsRequest]:
        cursor = self._get_connection().cursor()
        try:
            if principal_id is not None:
                self._fetch_principal(cursor, principal_id)
                cursor.execute(
                    f"SELECT {_REQUEST_COLUMNS} FROM rights_request "
                    "WHERE principal_id = ? ORDER BY request_id",
                    principal_id,
                )
            else:
                cursor.execute(
                    f"SELECT {_REQUEST_COLUMNS} FROM rights_request ORDER BY request_id"
                )
            return [self._request_from_row(row) for row in cursor.fetchall()]
        finally:
            cursor.close()

    # ------------------------------------------------------------- FR5 retention
    def find_records_past_retention(
        self,
        category_id: int | None = None,
        as_of: date | None = None,
    ) -> list[RetentionRecordRow]:
        moment = as_of or date.today()
        query = (
            "SELECT pr.principal_id, pr.full_name, dc.category_name, pp.purpose_name, "
            "c.consent_date, rp.retention_days, "
            "DATEADD(DAY, rp.retention_days, c.consent_date) AS retention_end, "
            "DATEDIFF(DAY, DATEADD(DAY, rp.retention_days, c.consent_date), ?) AS days_overdue "
            "FROM consent_record c "
            "JOIN data_principal pr ON pr.principal_id = c.principal_id "
            "JOIN processing_purpose pp ON pp.purpose_id = c.purpose_id "
            "JOIN purpose_data_category pdc ON pdc.purpose_id = c.purpose_id "
            "JOIN data_category dc ON dc.category_id = pdc.category_id "
            "JOIN retention_policy rp ON rp.category_id = dc.category_id "
            "WHERE DATEADD(DAY, rp.retention_days, c.consent_date) < ?"
        )
        params: list[Any] = [moment, moment]
        if category_id is not None:
            query += " AND dc.category_id = ?"
            params.append(category_id)
        query += " ORDER BY days_overdue DESC, pr.principal_id, dc.category_name"
        cursor = self._get_connection().cursor()
        try:
            if category_id is not None:
                self._fetch_category(cursor, category_id)
            cursor.execute(query, *params)
            return [
                RetentionRecordRow(
                    row[0], row[1], row[2], row[3], row[4], row[5], row[6],
                    calculate_days_overdue(row[6], moment),
                )
                for row in cursor.fetchall()
            ]
        finally:
            cursor.close()

    # ------------------------------------------------------------- R1-R3
    def consent_rate_per_purpose(self, as_of: date | None = None) -> list[ConsentRateRow]:
        cursor = self._get_connection().cursor()
        try:
            if as_of is None:
                cursor.execute(
                    "SELECT purpose_id, purpose_name, total_records, active_records, "
                    "consent_rate_pct FROM vw_consent_rate_per_purpose "
                    "ORDER BY purpose_name"
                )
                return [
                    ConsentRateRow(row[0], row[1], row[2], row[3], row[4])
                    for row in cursor.fetchall()
                ]
            cursor.execute(
                "SELECT pp.purpose_id, pp.purpose_name, COUNT(c.consent_id) AS total_records, "
                "SUM(CASE WHEN c.status = 'Active' AND "
                "(c.expiry_date IS NULL OR c.expiry_date >= ?) THEN 1 ELSE 0 END) AS active_records "
                "FROM processing_purpose pp "
                "LEFT JOIN consent_record c ON c.purpose_id = pp.purpose_id "
                "GROUP BY pp.purpose_id, pp.purpose_name ORDER BY pp.purpose_name",
                as_of,
            )
            rows = []
            for row in cursor.fetchall():
                total = int(row[2] or 0)
                active = int(row[3] or 0)
                rows.append(
                    ConsentRateRow(row[0], row[1], total, active, percentage(active, total))
                )
            return rows
        finally:
            cursor.close()

    def requests_completed_on_time(self) -> RequestDeadlineSummary:
        cursor = self._get_connection().cursor()
        try:
            cursor.execute(
                "SELECT COUNT(*) AS total_requests, "
                "SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed_requests, "
                "SUM(CASE WHEN status = 'Completed' AND completed_on <= due_date "
                "THEN 1 ELSE 0 END) AS completed_on_time FROM rights_request"
            )
            row = cursor.fetchone()
            total = int(row[0] or 0)
            completed = int(row[1] or 0)
            on_time = int(row[2] or 0)
            return RequestDeadlineSummary(
                total, completed, on_time, percentage(on_time, total)
            )
        finally:
            cursor.close()

    def records_past_retention(
        self,
        as_of: date | None = None,
        category_id: int | None = None,
    ) -> list[RetentionRecordRow]:
        return self.find_records_past_retention(category_id=category_id, as_of=as_of)

    def refresh_expired_consents(self, as_of: date | None = None) -> int:
        moment = as_of or date.today()
        connection = self._get_connection()
        cursor = connection.cursor()
        try:
            cursor.execute(
                "SELECT COUNT(*) FROM consent_record WHERE status = 'Active' "
                "AND expiry_date IS NOT NULL AND expiry_date < ?",
                moment,
            )
            count = int(cursor.fetchone()[0])
            if count:
                cursor.execute(
                    "UPDATE consent_record SET status = 'Expired' WHERE status = 'Active' "
                    "AND expiry_date IS NOT NULL AND expiry_date < ?",
                    moment,
                )
                connection.commit()
                self._log("EXPIRE_CONSENTS", None, {"count": count})
            else:
                connection.rollback()
            return count
        except Exception:
            connection.rollback()
            raise
        finally:
            cursor.close()

    # ------------------------------------------------------------- internals
    def _fetch_principal(self, cursor, principal_id: int):
        cursor.execute(
            f"SELECT {_PRINCIPAL_COLUMNS} FROM data_principal WHERE principal_id = ?",
            principal_id,
        )
        row = cursor.fetchone()
        if row is None:
            raise RecordNotFoundException(
                f"Data principal with ID {principal_id} was not found.",
                entity="DataPrincipal",
                record_id=principal_id,
            )
        return row

    def _fetch_purpose(self, cursor, purpose_id: int):
        cursor.execute(
            f"SELECT {_PURPOSE_COLUMNS} FROM processing_purpose WHERE purpose_id = ?",
            purpose_id,
        )
        row = cursor.fetchone()
        if row is None:
            raise RecordNotFoundException(
                f"Processing purpose with ID {purpose_id} was not found.",
                entity="ProcessingPurpose",
                record_id=purpose_id,
            )
        return self._purpose_from_row(row)

    def _fetch_category(self, cursor, category_id: int):
        cursor.execute(
            f"SELECT {_CATEGORY_COLUMNS} FROM data_category WHERE category_id = ?",
            category_id,
        )
        row = cursor.fetchone()
        if row is None:
            raise RecordNotFoundException(
                f"Data category with ID {category_id} was not found.",
                entity="DataCategory",
                record_id=category_id,
            )
        return self._category_from_row(row)

    def _fetch_consent(self, cursor, principal_id: int, purpose_id: int):
        cursor.execute(
            f"SELECT {_CONSENT_COLUMNS} FROM consent_record "
            "WHERE principal_id = ? AND purpose_id = ?",
            principal_id,
            purpose_id,
        )
        row = cursor.fetchone()
        return self._consent_from_row(row) if row else None

    def _fetch_request(self, cursor, request_id: int, lock: bool = False):
        hint = " WITH (UPDLOCK, ROWLOCK)" if lock else ""
        cursor.execute(
            f"SELECT {_REQUEST_COLUMNS} FROM rights_request{hint} WHERE request_id = ?",
            request_id,
        )
        row = cursor.fetchone()
        if row is None:
            raise RecordNotFoundException(
                f"Rights request with ID {request_id} was not found.",
                entity="RightsRequest",
                record_id=request_id,
            )
        return self._request_from_row(row)

    def _find_legal_hold(self, cursor, principal_id: int):
        cursor.execute(
            "SELECT TOP 1 rp.policy_id, rp.legal_basis, dc.category_id, dc.category_name "
            "FROM consent_record c "
            "JOIN purpose_data_category pdc ON pdc.purpose_id = c.purpose_id "
            "JOIN data_category dc ON dc.category_id = pdc.category_id "
            "JOIN retention_policy rp ON rp.category_id = dc.category_id "
            "WHERE c.principal_id = ? AND rp.legal_hold = 1 "
            "ORDER BY dc.category_id",
            principal_id,
        )
        return cursor.fetchone()

    def _apply_erasure(
        self,
        cursor,
        request: RightsRequest,
        moment: date,
        reason: str | None,
    ) -> ErasureRefusedException | None:
        """Apply BR4. Returns an exception to raise after the caller commits."""
        hold = self._find_legal_hold(cursor, request.principal_id)
        if hold is not None:
            basis = hold[1] or "legal obligation"
            category_name = hold[3]
            refusal = (
                f"Erasure refused: a legal retention period applies to "
                f"'{category_name}' ({basis})."
            )
            cursor.execute(
                "UPDATE rights_request SET status = 'Rejected', completed_on = ?, reason = ? "
                "WHERE request_id = ?",
                moment,
                refusal,
                request.request_id,
            )
            self._get_connection().commit()
            request.status = RightsRequest.STATUS_REJECTED
            request.completed_on = moment
            request.reason = refusal
            self._log(
                "ERASURE_REFUSED",
                request.request_id,
                {
                    "principal_id": request.principal_id,
                    "category": category_name,
                    "legal_basis": basis,
                    "reason": refusal,
                },
            )
            return ErasureRefusedException(
                refusal, category_name=category_name, legal_basis=basis
            )

        anonymised_name = f"ANONYMISED PRINCIPAL {request.principal_id}"
        anonymised_email = f"anonymised.{request.principal_id}@example.invalid"
        cursor.execute(
            "UPDATE data_principal SET full_name = ?, email = ?, phone = NULL "
            "WHERE principal_id = ?",
            anonymised_name,
            anonymised_email,
            request.principal_id,
        )
        cursor.execute(
            "UPDATE consent_record SET status = 'Withdrawn', withdrawn_on = ? "
            "WHERE principal_id = ?",
            datetime.now().replace(microsecond=0),
            request.principal_id,
        )
        completed_reason = (
            self._checked(require_optional_text, reason, "Reason", 500)
            or "Erasure completed: personal identifiers anonymised and consents withdrawn."
        )
        cursor.execute(
            "UPDATE rights_request SET status = 'Completed', completed_on = ?, reason = ? "
            "WHERE request_id = ?",
            moment,
            completed_reason,
            request.request_id,
        )
        self._get_connection().commit()
        request.status = RightsRequest.STATUS_COMPLETED
        request.completed_on = moment
        request.reason = completed_reason
        self._log(
            "ERASE_DATA",
            request.request_id,
            {"principal_id": request.principal_id, "completed_on": moment.isoformat()},
        )
        return None
