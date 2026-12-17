"""Read-only result objects used by the reports and retention screen."""

from datetime import date
from decimal import Decimal


class ConsentRateRow:
    """One row of report R1 (consent rate per purpose)."""

    def __init__(
        self,
        purpose_id: int = 0,
        purpose_name: str = "",
        total_records: int = 0,
        active_records: int = 0,
        consent_rate_pct: Decimal | float = 0,
    ) -> None:
        self._purpose_id = purpose_id
        self._purpose_name = purpose_name
        self._total_records = total_records
        self._active_records = active_records
        self._consent_rate_pct = Decimal(str(consent_rate_pct)).quantize(Decimal("0.01"))

    @property
    def purpose_id(self) -> int:
        return self._purpose_id

    @purpose_id.setter
    def purpose_id(self, value: int) -> None:
        self._purpose_id = value

    @property
    def purpose_name(self) -> str:
        return self._purpose_name

    @purpose_name.setter
    def purpose_name(self, value: str) -> None:
        self._purpose_name = value

    @property
    def total_records(self) -> int:
        return self._total_records

    @total_records.setter
    def total_records(self, value: int) -> None:
        self._total_records = value

    @property
    def active_records(self) -> int:
        return self._active_records

    @active_records.setter
    def active_records(self, value: int) -> None:
        self._active_records = value

    @property
    def consent_rate_pct(self) -> Decimal:
        return self._consent_rate_pct

    @consent_rate_pct.setter
    def consent_rate_pct(self, value: Decimal | float) -> None:
        self._consent_rate_pct = Decimal(str(value)).quantize(Decimal("0.01"))

    def __str__(self) -> str:
        return (
            f"ConsentRateRow(purpose='{self._purpose_name}', total={self._total_records}, "
            f"active={self._active_records}, rate={self._consent_rate_pct}%)"
        )

    def __eq__(self, other) -> bool:
        return isinstance(other, ConsentRateRow) and vars(self) == vars(other)

    def __repr__(self) -> str:
        return self.__str__()


class RequestDeadlineSummary:
    """Summary returned by report R2 (requests completed within the deadline)."""

    def __init__(
        self,
        total_requests: int = 0,
        completed_requests: int = 0,
        completed_on_time: int = 0,
        compliance_rate_pct: Decimal | float = 0,
    ) -> None:
        self._total_requests = total_requests
        self._completed_requests = completed_requests
        self._completed_on_time = completed_on_time
        self._compliance_rate_pct = Decimal(str(compliance_rate_pct)).quantize(Decimal("0.01"))

    @property
    def total_requests(self) -> int:
        return self._total_requests

    @total_requests.setter
    def total_requests(self, value: int) -> None:
        self._total_requests = value

    @property
    def completed_requests(self) -> int:
        return self._completed_requests

    @completed_requests.setter
    def completed_requests(self, value: int) -> None:
        self._completed_requests = value

    @property
    def completed_on_time(self) -> int:
        return self._completed_on_time

    @completed_on_time.setter
    def completed_on_time(self, value: int) -> None:
        self._completed_on_time = value

    @property
    def compliance_rate_pct(self) -> Decimal:
        return self._compliance_rate_pct

    @compliance_rate_pct.setter
    def compliance_rate_pct(self, value: Decimal | float) -> None:
        self._compliance_rate_pct = Decimal(str(value)).quantize(Decimal("0.01"))

    def __str__(self) -> str:
        return (
            f"RequestDeadlineSummary(total={self._total_requests}, "
            f"completed={self._completed_requests}, on_time={self._completed_on_time}, "
            f"compliance={self._compliance_rate_pct}%)"
        )

    def __eq__(self, other) -> bool:
        return isinstance(other, RequestDeadlineSummary) and vars(self) == vars(other)

    def __repr__(self) -> str:
        return self.__str__()


class RetentionRecordRow:
    """One record that has outlived its retention period (FR5 / R3)."""

    def __init__(
        self,
        principal_id: int = 0,
        principal_name: str = "",
        category_name: str = "",
        purpose_name: str = "",
        consent_date: date | None = None,
        retention_days: int = 0,
        retention_end_date: date | None = None,
        days_overdue: int = 0,
    ) -> None:
        self._principal_id = principal_id
        self._principal_name = principal_name
        self._category_name = category_name
        self._purpose_name = purpose_name
        self._consent_date = consent_date
        self._retention_days = retention_days
        self._retention_end_date = retention_end_date
        self._days_overdue = days_overdue

    @property
    def principal_id(self) -> int:
        return self._principal_id

    @principal_id.setter
    def principal_id(self, value: int) -> None:
        self._principal_id = value

    @property
    def principal_name(self) -> str:
        return self._principal_name

    @principal_name.setter
    def principal_name(self, value: str) -> None:
        self._principal_name = value

    @property
    def category_name(self) -> str:
        return self._category_name

    @category_name.setter
    def category_name(self, value: str) -> None:
        self._category_name = value

    @property
    def purpose_name(self) -> str:
        return self._purpose_name

    @purpose_name.setter
    def purpose_name(self, value: str) -> None:
        self._purpose_name = value

    @property
    def consent_date(self) -> date | None:
        return self._consent_date

    @consent_date.setter
    def consent_date(self, value: date | None) -> None:
        self._consent_date = value

    @property
    def retention_days(self) -> int:
        return self._retention_days

    @retention_days.setter
    def retention_days(self, value: int) -> None:
        self._retention_days = value

    @property
    def retention_end_date(self) -> date | None:
        return self._retention_end_date

    @retention_end_date.setter
    def retention_end_date(self, value: date | None) -> None:
        self._retention_end_date = value

    @property
    def days_overdue(self) -> int:
        return self._days_overdue

    @days_overdue.setter
    def days_overdue(self, value: int) -> None:
        self._days_overdue = value

    def __str__(self) -> str:
        return (
            f"RetentionRecordRow(principal='{self._principal_name}', "
            f"category='{self._category_name}', end={self._retention_end_date}, "
            f"days_overdue={self._days_overdue})"
        )

    def __eq__(self, other) -> bool:
        return isinstance(other, RetentionRecordRow) and vars(self) == vars(other)

    def __repr__(self) -> str:
        return self.__str__()
