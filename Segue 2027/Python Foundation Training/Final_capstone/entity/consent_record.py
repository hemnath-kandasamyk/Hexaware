"""Consent record: what a principal agreed to, for which purpose, and when."""

from datetime import date


class ConsentRecord:
    """Represents one row of the ``consent_record`` table."""

    STATUS_ACTIVE = "Active"
    STATUS_WITHDRAWN = "Withdrawn"
    STATUS_EXPIRED = "Expired"
    STATUSES = (STATUS_ACTIVE, STATUS_WITHDRAWN, STATUS_EXPIRED)

    def __init__(
        self,
        consent_id: int = 0,
        principal_id: int = 0,
        purpose_id: int = 0,
        consent_date: date | None = None,
        expiry_date: date | None = None,
        status: str = STATUS_ACTIVE,
        withdrawn_on: date | None = None,
    ) -> None:
        self._consent_id = consent_id
        self._principal_id = principal_id
        self._purpose_id = purpose_id
        self._consent_date = consent_date
        self._expiry_date = expiry_date
        self._status = status
        self._withdrawn_on = withdrawn_on

    @property
    def consent_id(self) -> int:
        return self._consent_id

    @consent_id.setter
    def consent_id(self, value: int) -> None:
        self._consent_id = value

    @property
    def principal_id(self) -> int:
        return self._principal_id

    @principal_id.setter
    def principal_id(self, value: int) -> None:
        self._principal_id = value

    @property
    def purpose_id(self) -> int:
        return self._purpose_id

    @purpose_id.setter
    def purpose_id(self, value: int) -> None:
        self._purpose_id = value

    @property
    def consent_date(self) -> date | None:
        return self._consent_date

    @consent_date.setter
    def consent_date(self, value: date | None) -> None:
        self._consent_date = value

    @property
    def expiry_date(self) -> date | None:
        return self._expiry_date

    @expiry_date.setter
    def expiry_date(self, value: date | None) -> None:
        self._expiry_date = value

    @property
    def status(self) -> str:
        return self._status

    @status.setter
    def status(self, value: str) -> None:
        self._status = value

    @property
    def withdrawn_on(self) -> date | None:
        return self._withdrawn_on

    @withdrawn_on.setter
    def withdrawn_on(self, value: date | None) -> None:
        self._withdrawn_on = value

    def __str__(self) -> str:
        return (
            f"ConsentRecord(id={self._consent_id}, principal_id={self._principal_id}, "
            f"purpose_id={self._purpose_id}, status='{self._status}', "
            f"consent_date={self._consent_date}, expiry_date={self._expiry_date}, "
            f"withdrawn_on={self._withdrawn_on})"
        )

    def __repr__(self) -> str:
        return self.__str__()
