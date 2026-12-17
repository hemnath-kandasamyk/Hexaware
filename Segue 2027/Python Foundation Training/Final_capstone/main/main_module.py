"""Menu-driven console application (presentation layer)."""

from __future__ import annotations

import json
from datetime import date

from dao.activity_log_dao import ActivityLogDao
from dao.in_memory_service_impl import InMemoryPrivacyServiceImpl
from dao.privacy_service import PrivacyService
from dao.privacy_service_impl import PrivacyServiceImpl
from dao.rules import ALLOWED_TRANSITIONS
from entity.data_category import DataCategory
from entity.rights_request import RightsRequest
from exception.consent_not_valid_exception import ConsentNotValidException
from exception.consent_withdrawn_exception import ConsentWithdrawnException
from exception.duplicate_record_exception import DuplicateRecordException
from exception.erasure_refused_exception import ErasureRefusedException
from exception.invalid_data_exception import InvalidDataException
from exception.privacy_exception import PrivacyException
from exception.record_not_found_exception import RecordNotFoundException
from exception.request_overdue_exception import RequestOverdueException
from util.console_utils import (
    print_error,
    print_info,
    print_section,
    print_success,
    print_table,
    print_warning,
)
from util.date_utils import format_date, format_datetime
from util.db_connection import DatabaseConnection
from util.property_reader import PropertyReader
from util.validators import (
    parse_date,
    parse_positive_int,
    validate_choice,
)


class MainModule:
    """Loop-driven console menu; every failure becomes a friendly message."""

    MENU_ITEMS = {
        "1": ("Register data principal", "FR1"),
        "2": ("Register processing purpose", "FR1"),
        "3": ("Register data category", "FR1"),
        "4": ("Link purpose to data category", "FR1"),
        "5": ("Capture consent", "FR2"),
        "6": ("Withdraw consent", "FR2"),
        "7": ("Check if processing is permitted", "FR3"),
        "8": ("Raise access / erasure request", "FR4"),
        "9": ("Update request status", "FR4"),
        "10": ("Identify records past retention", "FR5"),
        "11": ("Report R1: Consent rate per purpose", ""),
        "12": ("Report R2: Requests completed within deadline", ""),
        "13": ("Report R3: Records past retention period", ""),
        "14": ("Show activity log and counts", ""),
        "15": ("View master data and rights requests", ""),
    }

    def __init__(
        self,
        service: PrivacyService,
        activity_log: ActivityLogDao,
        store_label: str,
        settings: PropertyReader | None = None,
    ) -> None:
        self._service = service
        self._activity_log = activity_log
        self._store_label = store_label
        self._settings = settings or PropertyReader.default()

    # ------------------------------------------------------------- factory
    @classmethod
    def create(cls, settings: PropertyReader | None = None) -> "MainModule":
        settings = settings or PropertyReader.default()
        activity_log = ActivityLogDao(settings)
        mode = (settings.get("app.mode", "auto") or "auto").strip().lower()
        service: PrivacyService
        label: str

        wants_sql = mode in {"sqlserver", "sql-server", "sql", "db"}
        wants_memory = mode in {"memory", "in-memory", "offline", "demo"}

        if wants_sql or mode == "auto":
            database = DatabaseConnection(settings)
            if database.test_connection():
                candidate = PrivacyServiceImpl(settings, activity_log=activity_log)
                try:
                    candidate.list_principals()  # verifies the SQL scripts were run
                    service = candidate
                    label = f"SQL Server ({settings.get('db.database', 'privacy_consent_db')})"
                except Exception as exc:
                    candidate.close()
                    print_warning(
                        "SQL Server is reachable but the schema could not be read. "
                        f"Run the scripts in sql/ first. Details: {exc}"
                    )
                    service = InMemoryPrivacyServiceImpl(activity_log=activity_log)
                    label = "In-memory demo store (seeded sample data)"
            else:
                if wants_sql:
                    print_warning(
                        "SQL Server is not reachable. Falling back to the in-memory demo store. "
                        "Details: " + (database.last_error or "connection refused")
                    )
                service = InMemoryPrivacyServiceImpl(activity_log=activity_log)
                label = "In-memory demo store (seeded sample data)"
        elif wants_memory:
            service = InMemoryPrivacyServiceImpl(activity_log=activity_log)
            label = "In-memory demo store (seeded sample data)"
        else:
            print_warning(f"Unknown app.mode '{mode}'; using the in-memory demo store.")
            service = InMemoryPrivacyServiceImpl(activity_log=activity_log)
            label = "In-memory demo store (seeded sample data)"

        try:
            expired = service.refresh_expired_consents()
            if expired:
                print_info(f"{expired} consent record(s) were marked Expired at startup.")
        except Exception as exc:
            print_warning(f"Could not refresh expired consents at startup: {exc}")

        return cls(service, activity_log, label, settings)

    # ------------------------------------------------------------- main loop
    def run(self) -> None:
        self._print_banner()
        running = True
        while running:
            self._print_menu()
            try:
                choice = input("Enter choice: ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if choice in {"0", "q", "Q", "exit", "EXIT"}:
                break
            handler = self._handlers().get(choice)
            if handler is None:
                print_error("Please enter a number between 0 and 15.")
                continue
            self._dispatch(handler)
        print_section("Goodbye")
        print_info("Closing connections. Thank you for using the consent console.")
        try:
            self._service.close()
        except Exception:
            pass
        try:
            self._activity_log.close()
        except Exception:
            pass

    def _print_banner(self) -> None:
        print_section("Data Privacy and Consent Management System")
        print_info(f"Data store : {self._store_label}")
        log_location = (
            "MongoDB database -> collection activity_log"
            if self._activity_log.mode == "mongo"
            else f"local fallback file -> {self._activity_log.fallback_path}"
        )
        print_info(f"Activity log: {log_location}")
        print_info(f"Today       : {date.today().isoformat()}")
        if self._activity_log.mode != "mongo" and self._activity_log.mongo_error:
            print_warning(self._activity_log.mongo_error)

    def _print_menu(self) -> None:
        print()
        print("=" * 78)
        print(" Data Privacy and Consent Management System")
        print("=" * 78)
        for key in [str(i) for i in range(1, 16)]:
            label, reference = self.MENU_ITEMS[key]
            suffix = f"  ({reference})" if reference else ""
            print(f" {key:>2}. {label}{suffix}")
        print("  0. Exit")
        print("-" * 78)

    def _handlers(self) -> dict:
        return {
            "1": self._register_principal,
            "2": self._register_purpose,
            "3": self._register_category,
            "4": self._link_purpose_category,
            "5": self._capture_consent,
            "6": self._withdraw_consent,
            "7": self._check_processing,
            "8": self._raise_request,
            "9": self._update_request_status,
            "10": self._find_past_retention,
            "11": self._report_r1,
            "12": self._report_r2,
            "13": self._report_r3,
            "14": self._show_activity_log,
            "15": self._show_master_data,
        }

    def _dispatch(self, handler) -> None:
        try:
            handler()
        except ErasureRefusedException as exc:
            print_error(str(exc))
            print_info("The erasure request was marked Rejected and the reason was stored (BR4).")
        except RequestOverdueException as exc:
            print_error(str(exc))
            print_info("Use option 9 again: overdue requests are escalated before the status change.")
        except ConsentWithdrawnException as exc:
            print_error(str(exc))
            print_info("Processing is blocked immediately after withdrawal (BR2).")
        except ConsentNotValidException as exc:
            print_error(str(exc))
            print_info("Processing is permitted only with active, unexpired consent (BR1).")
        except RecordNotFoundException as exc:
            print_error(str(exc))
        except DuplicateRecordException as exc:
            print_error(str(exc))
        except InvalidDataException as exc:
            print_error(str(exc))
        except PrivacyException as exc:
            print_error(str(exc))
        except ValueError as exc:
            print_error(str(exc))
        except ConnectionError as exc:
            print_error(str(exc))
        except Exception as exc:  # never let the menu crash
            print_error(f"Unexpected error: {exc}")
            print_info("The menu will continue. Check the database and configuration if this repeats.")

    # ------------------------------------------------------------- prompts
    @staticmethod
    def _ask_int(prompt: str, field: str = "ID") -> int:
        while True:
            raw = input(prompt).strip()
            try:
                return parse_positive_int(raw, field)
            except ValueError as exc:
                print_error(str(exc))

    @staticmethod
    def _ask_date(
        prompt: str,
        field: str = "Date",
        default: date | None = None,
        allow_empty: bool = False,
    ) -> date | None:
        while True:
            raw = input(prompt).strip()
            if not raw:
                if allow_empty:
                    return None
                if default is not None:
                    return default
            try:
                return parse_date(raw, field)
            except ValueError as exc:
                print_error(str(exc))

    @staticmethod
    def _ask_choice(prompt: str, allowed, field: str) -> str:
        while True:
            raw = input(prompt).strip()
            try:
                return validate_choice(raw, allowed, field)
            except ValueError as exc:
                print_error(str(exc))

    @staticmethod
    def _ask_yes_no(prompt: str, default: bool = False) -> bool:
        while True:
            raw = input(prompt).strip().lower()
            if not raw:
                return default
            if raw in {"y", "yes"}:
                return True
            if raw in {"n", "no"}:
                return False
            print_error("Please answer 'y' or 'n'.")

    # ------------------------------------------------------------- display
    def _print_principals(self) -> None:
        principals = self._service.list_principals()
        print_table(
            ("ID", "Name", "E-mail", "Phone", "Registered"),
            [
                (
                    p.principal_id,
                    p.full_name,
                    p.email,
                    p.phone,
                    format_date(p.registered_on),
                )
                for p in principals
            ],
            empty_message="No data principals registered yet.",
        )

    def _print_purposes(self) -> None:
        print_table(
            ("ID", "Purpose", "Description"),
            [
                (p.purpose_id, p.purpose_name, p.description)
                for p in self._service.list_purposes()
            ],
            empty_message="No processing purposes registered yet.",
        )

    def _print_categories(self) -> None:
        print_table(
            ("ID", "Category", "Sensitivity"),
            [
                (c.category_id, c.category_name, c.sensitivity)
                for c in self._service.list_categories()
            ],
            empty_message="No data categories registered yet.",
        )

    def _print_links(self) -> None:
        purposes = {p.purpose_id: p.purpose_name for p in self._service.list_purposes()}
        categories = {
            c.category_id: c.category_name for c in self._service.list_categories()
        }
        print_table(
            ("Purpose ID", "Purpose", "Category ID", "Category"),
            [
                (
                    link.purpose_id,
                    purposes.get(link.purpose_id, "?"),
                    link.category_id,
                    categories.get(link.category_id, "?"),
                )
                for link in self._service.list_purpose_categories()
            ],
            empty_message="No purpose-to-category links yet.",
        )

    def _print_consents(self) -> None:
        principals = {
            p.principal_id: p.full_name for p in self._service.list_principals()
        }
        purposes = {p.purpose_id: p.purpose_name for p in self._service.list_purposes()}
        print_table(
            ("ID", "Principal", "Purpose", "Consent", "Expiry", "Status", "Withdrawn"),
            [
                (
                    c.consent_id,
                    principals.get(c.principal_id, f"#{c.principal_id}"),
                    purposes.get(c.purpose_id, f"#{c.purpose_id}"),
                    format_date(c.consent_date),
                    format_date(c.expiry_date),
                    c.status,
                    format_datetime(c.withdrawn_on),
                )
                for c in self._service.list_consents()
            ],
            empty_message="No consent records captured yet.",
        )

    def _print_requests(self) -> None:
        principals = {
            p.principal_id: p.full_name for p in self._service.list_principals()
        }
        print_table(
            ("ID", "Principal", "Type", "Requested", "Due", "Status", "Completed", "Reason"),
            [
                (
                    r.request_id,
                    principals.get(r.principal_id, f"#{r.principal_id}"),
                    r.request_type,
                    format_date(r.request_date),
                    format_date(r.due_date),
                    r.status,
                    format_date(r.completed_on),
                    r.reason,
                )
                for r in self._service.list_requests()
            ],
            empty_message="No rights requests raised yet.",
        )

    def _print_policies(self) -> None:
        categories = {
            c.category_id: c.category_name for c in self._service.list_categories()
        }
        print_table(
            ("ID", "Category", "Retention days", "Legal hold", "Legal basis"),
            [
                (
                    p.policy_id,
                    categories.get(p.category_id, f"#{p.category_id}"),
                    p.retention_days,
                    "Yes" if p.legal_hold else "No",
                    p.legal_basis,
                )
                for p in self._service.list_retention_policies()
            ],
            empty_message="No retention policies defined yet.",
        )

    # ------------------------------------------------------------- FR1
    def _register_principal(self) -> None:
        print_section("FR1 - Register data principal")
        full_name = input("Full name: ").strip()
        email = input("E-mail (unique): ").strip()
        phone = input("Phone (optional): ").strip()
        principal = self._service.add_principal(full_name, email, phone)
        print_success(f"Data principal registered with ID {principal.principal_id}.")

    def _register_purpose(self) -> None:
        print_section("FR1 - Register processing purpose")
        name = input("Purpose name: ").strip()
        description = input("Description (optional): ").strip()
        purpose = self._service.add_purpose(name, description)
        print_success(f"Processing purpose registered with ID {purpose.purpose_id}.")

    def _register_category(self) -> None:
        print_section("FR1 - Register data category")
        name = input("Category name: ").strip()
        sensitivity = input("Sensitivity (Low/Medium/High) [Medium]: ").strip() or "Medium"
        category: DataCategory = self._service.add_category(name, sensitivity)
        print_success(f"Data category registered with ID {category.category_id}.")
        raw = input(
            "Retention period in days for this category (blank to skip): "
        ).strip()
        if raw:
            days = parse_positive_int(raw, "Retention days")
            legal_hold = self._ask_yes_no("Does a legal hold apply? (y/n) [n]: ", False)
            basis = input("Legal basis (optional): ").strip()
            policy = self._service.set_retention_policy(
                category.category_id, days, legal_hold, basis
            )
            print_success(
                f"Retention policy {policy.policy_id} saved: {policy.retention_days} days, "
                f"legal hold {'yes' if policy.legal_hold else 'no'}."
            )

    def _link_purpose_category(self) -> None:
        print_section("FR1 - Link purpose to data category")
        print("\nProcessing purposes:")
        self._print_purposes()
        print("\nData categories:")
        self._print_categories()
        print("\nExisting links:")
        self._print_links()
        purpose_id = self._ask_int("\nPurpose ID: ", "Purpose ID")
        category_id = self._ask_int("Category ID: ", "Category ID")
        self._service.link_purpose_category(purpose_id, category_id)
        print_success(
            f"Purpose {purpose_id} is now linked to data category {category_id}."
        )

    # ------------------------------------------------------------- FR2
    def _capture_consent(self) -> None:
        print_section("FR2 - Capture consent")
        print("\nData principals:")
        self._print_principals()
        print("\nProcessing purposes:")
        self._print_purposes()
        principal_id = self._ask_int("\nPrincipal ID: ", "Principal ID")
        purpose_id = self._ask_int("Purpose ID: ", "Purpose ID")
        consent_date = self._ask_date(
            "Consent date (YYYY-MM-DD) [today]: ", "Consent date", date.today()
        )
        expiry = self._ask_date(
            "Expiry date (YYYY-MM-DD, blank = no expiry): ",
            "Expiry date",
            None,
            True,
        )
        consent = self._service.capture_consent(
            principal_id, purpose_id, consent_date, expiry
        )
        print_success(
            f"Consent stored with ID {consent.consent_id} and status '{consent.status}'."
        )
        print_info(
            f"Principal {principal_id}, purpose {purpose_id}, "
            f"consent date {format_date(consent.consent_date)}, "
            f"expiry {format_date(consent.expiry_date)}."
        )

    def _withdraw_consent(self) -> None:
        print_section("FR2 - Withdraw consent")
        print("\nCurrent consent records:")
        self._print_consents()
        principal_id = self._ask_int("\nPrincipal ID: ", "Principal ID")
        purpose_id = self._ask_int("Purpose ID: ", "Purpose ID")
        consent = self._service.withdraw_consent(principal_id, purpose_id)
        print_success(
            f"Consent {consent.consent_id} is now '{consent.status}' as of "
            f"{format_datetime(consent.withdrawn_on)} (BR2: effective immediately)."
        )

    # ------------------------------------------------------------- FR3
    def _check_processing(self) -> None:
        print_section("FR3 - Check if processing is permitted")
        print("\nData principals:")
        self._print_principals()
        print("\nProcessing purposes:")
        self._print_purposes()
        principal_id = self._ask_int("\nPrincipal ID: ", "Principal ID")
        purpose_id = self._ask_int("Purpose ID: ", "Purpose ID")
        try:
            consent = self._service.check_processing_permitted(
                principal_id, purpose_id
            )
        except (ConsentNotValidException, ConsentWithdrawnException) as exc:
            print_error(f"Processing is NOT permitted: {exc}")
            return
        print_success("Processing is PERMITTED.")
        print_info(
            f"Consent {consent.consent_id} is '{consent.status}' until "
            f"{format_date(consent.expiry_date)} (no expiry means open-ended)."
        )

    # ------------------------------------------------------------- FR4
    def _raise_request(self) -> None:
        print_section("FR4 - Raise access / erasure request")
        print("\nData principals:")
        self._print_principals()
        principal_id = self._ask_int("\nPrincipal ID: ", "Principal ID")
        request_type = self._ask_choice(
            "Request type (Access/Erasure): ", RightsRequest.TYPES, "Request type"
        )
        request_date = self._ask_date(
            "Request date (YYYY-MM-DD) [today]: ", "Request date", date.today()
        )
        request = self._service.raise_request(
            principal_id, request_type, request_date
        )
        print_success(f"Rights request {request.request_id} raised.")
        print_info(
            f"Type {request.request_type}, status {request.status}, "
            f"due on {format_date(request.due_date)} (30-day deadline)."
        )

    def _update_request_status(self) -> None:
        print_section("FR4 - Update request status")
        escalated = self._service.escalate_overdue_requests()
        if escalated:
            print_warning(
                f"{len(escalated)} overdue request(s) were marked Escalated (BR3)."
            )
        print("\nRights requests:")
        self._print_requests()
        request_id = self._ask_int("\nRequest ID: ", "Request ID")
        request = self._service.get_request(request_id)
        if request.status in RightsRequest.FINAL_STATUSES:
            print_info(
                f"Request {request_id} is already final ('{request.status}') and cannot change."
            )
            return
        allowed = sorted(ALLOWED_TRANSITIONS.get(request.status, set()))
        if not allowed:
            print_info(f"No transitions are allowed from '{request.status}'.")
            return
        print_info(
            f"Current status '{request.status}'. Allowed next: {', '.join(allowed)}."
        )
        new_status = self._ask_choice(
            f"New status ({'/'.join(allowed)}): ", allowed, "New status"
        )
        reason = ""
        if new_status == RightsRequest.STATUS_REJECTED:
            reason = input("Reason for rejection (required): ").strip()
            if not reason:
                print_warning("No reason supplied; a default reason will be stored.")
        elif new_status == RightsRequest.STATUS_COMPLETED:
            reason = input("Completion note (optional): ").strip()
        request = self._service.update_request_status(request_id, new_status, reason)
        print_success(
            f"Request {request_id} is now '{request.status}'"
            f" (completed on {format_date(request.completed_on)})."
        )
        if request.reason:
            print_info(f"Reason / note: {request.reason}")

    # ------------------------------------------------------------- FR5 / R3
    def _retention_rows(self):
        raw = input("Category ID filter (blank = all categories): ").strip()
        category_id = None
        if raw:
            category_id = parse_positive_int(raw, "Category ID")
            policies = {
                p.category_id: p for p in self._service.list_retention_policies()
            }
            if category_id not in policies:
                self._service.get_category(category_id)
                print_warning(
                    f"No retention policy is defined for category {category_id}; "
                    "no records can be evaluated for it."
                )
                return []
        elif not self._service.list_retention_policies():
            print_warning(
                "No retention policies are defined. Register a category with a retention "
                "period or run sql/02_sample_data.sql."
            )
            return []
        return self._service.find_records_past_retention(category_id=category_id)

    @staticmethod
    def _retention_table(rows) -> None:
        print_table(
            (
                "Principal ID",
                "Principal",
                "Category",
                "Purpose",
                "Collected",
                "Days kept",
                "Retention end",
                "Days overdue",
            ),
            [
                (
                    row.principal_id,
                    row.principal_name,
                    row.category_name,
                    row.purpose_name,
                    format_date(row.consent_date),
                    row.retention_days,
                    format_date(row.retention_end_date),
                    row.days_overdue,
                )
                for row in rows
            ],
            empty_message="No records are past their retention period.",
        )

    def _find_past_retention(self) -> None:
        print_section("FR5 - Identify records past their retention period")
        print_info(
            "Retention end date = consent (collection) date + retention days. "
            "Only end dates before today are listed."
        )
        rows = self._retention_rows()
        self._retention_table(rows)
        if rows:
            print_info(f"{len(rows)} record(s) have outlived their retention period.")

    # ------------------------------------------------------------- R1-R3
    def _report_r1(self) -> None:
        print_section("Report R1 - Consent rate per purpose")
        rows = self._service.consent_rate_per_purpose()
        print_table(
            ("Purpose ID", "Purpose", "Total records", "Active records", "Consent rate %"),
            [
                (
                    row.purpose_id,
                    row.purpose_name,
                    row.total_records,
                    row.active_records,
                    f"{row.consent_rate_pct:.2f}",
                )
                for row in rows
            ],
            empty_message="No purposes have been registered yet.",
        )
        print_info("Rate = active, unexpired consents / all consent records for the purpose.")

    def _report_r2(self) -> None:
        print_section("Report R2 - Requests completed within the deadline")
        summary = self._service.requests_completed_on_time()
        print_table(
            ("Total requests", "Completed", "Completed on time", "On-time rate %"),
            [
                (
                    summary.total_requests,
                    summary.completed_requests,
                    summary.completed_on_time,
                    f"{summary.compliance_rate_pct:.2f}",
                )
            ],
        )
        print_info("On-time = status Completed and completion date on or before the due date.")

    def _report_r3(self) -> None:
        print_section("Report R3 - Records past retention period")
        rows = self._service.records_past_retention()
        self._retention_table(rows)
        if rows:
            print_info(f"{len(rows)} record(s) are past retention.")

    # ------------------------------------------------------------- activity log
    def _show_activity_log(self) -> None:
        print_section("Activity log (MongoDB)")
        if self._activity_log.mode == "mongo":
            print_info("Source: MongoDB collection 'activity_log'.")
        else:
            print_info(f"Source: local fallback file {self._activity_log.fallback_path}.")
            if self._activity_log.mongo_error:
                print_warning(self._activity_log.mongo_error)

        counts = self._activity_log.count_by_operation()
        print("\nOperations by count:")
        print_table(
            ("Operation", "Count"),
            counts,
            empty_message="No activity has been recorded yet.",
        )

        while True:
            print("\n 1. Recent activity")
            print(" 2. Find by record ID")
            print(" 3. Find by date range")
            print(" 0. Back to main menu")
            choice = input("Log choice: ").strip()
            if choice in {"0", ""}:
                return
            if choice == "1":
                documents = self._activity_log.recent(25)
            elif choice == "2":
                record_id = self._ask_int("Record ID: ", "Record ID")
                documents = self._activity_log.find_by_record(record_id)
            elif choice == "3":
                start = self._ask_date("Start date (YYYY-MM-DD): ", "Start date")
                end = self._ask_date("End date (YYYY-MM-DD): ", "End date")
                if start > end:
                    print_error("Start date cannot be after end date.")
                    continue
                documents = self._activity_log.find_by_date_range(start, end)
            else:
                print_error("Please choose 0, 1, 2 or 3.")
                continue
            self._print_activity_documents(documents)

    @staticmethod
    def _print_activity_documents(documents) -> None:
        rows = []
        for document in documents:
            details = document.get("details") or {}
            detail_text = json.dumps(details, ensure_ascii=False, default=str)
            rows.append(
                (
                    document.get("timestamp", "-"),
                    document.get("operation", "-"),
                    document.get("record_id", "-"),
                    document.get("performed_by", "-"),
                    detail_text,
                )
            )
        print_table(
            ("Timestamp (UTC)", "Operation", "Record", "Performed by", "Details"),
            rows,
            empty_message="No activity documents matched.",
        )

    # ------------------------------------------------------------- utility view
    def _show_master_data(self) -> None:
        print_section("Master data and rights requests")
        print("\nData principals:")
        self._print_principals()
        print("\nProcessing purposes:")
        self._print_purposes()
        print("\nData categories:")
        self._print_categories()
        print("\nPurpose-to-category links:")
        self._print_links()
        print("\nRetention policies:")
        self._print_policies()
        print("\nConsent records:")
        self._print_consents()
        print("\nRights requests:")
        self._print_requests()
