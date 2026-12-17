"""Rights request (access or erasure) and its workflow state."""

from datetime import date


class RightsRequest:
    """Represents one row of the ``rights_request`` table."""

    TYPE_ACCESS = "Access"
    TYPE_ERASURE = "Erasure"
    TYPES = (TYPE_ACCESS, TYPE_ERASURE)

    STATUS_RECEIVED = "Received"
    STATUS_IN_PROGRESS = "InProgress"
    STATUS_COMPLETED = "Completed"
    STATUS_REJECTED = "Rejected"
    STATUS_ESCALATED = "Escalated"
    STATUSES = (
        STATUS_RECEIVED,
        STATUS_IN_PROGRESS,
        STATUS_COMPLETED,
        STATUS_REJECTED,
        STATUS_ESCALATED,
    )
    FINAL_STATUSES = (STATUS_COMPLETED, STATUS_REJECTED)

    def __init__(
        self,
        request_id: int = 0,
        principal_id: int = 0,
        request_type: str = TYPE_ACCESS,
        request_date: date | None = None,
        due_date: date | None = None,
        status: str = STATUS_RECEIVED,
        completed_on: date | None = None,
        reason: str = "",
    ) -> None:
        self._request_id = request_id
        self._principal_id = principal_id
        self._request_type = request_type
        self._request_date = request_date
        self._due_date = due_date
        self._status = status
        self._completed_on = completed_on
        self._reason = reason

    @property
    def request_id(self) -> int:
        return self._request_id

    @request_id.setter
    def request_id(self, value: int) -> None:
        self._request_id = value

    @property
    def principal_id(self) -> int:
        return self._principal_id

    @principal_id.setter
    def principal_id(self, value: int) -> None:
        self._principal_id = value

    @property
    def request_type(self) -> str:
        return self._request_type

    @request_type.setter
    def request_type(self, value: str) -> None:
        self._request_type = value

    @property
    def request_date(self) -> date | None:
        return self._request_date

    @request_date.setter
    def request_date(self, value: date | None) -> None:
        self._request_date = value

    @property
    def due_date(self) -> date | None:
        return self._due_date

    @due_date.setter
    def due_date(self, value: date | None) -> None:
        self._due_date = value

    @property
    def status(self) -> str:
        return self._status

    @status.setter
    def status(self, value: str) -> None:
        self._status = value

    @property
    def completed_on(self) -> date | None:
        return self._completed_on

    @completed_on.setter
    def completed_on(self, value: date | None) -> None:
        self._completed_on = value

    @property
    def reason(self) -> str:
        return self._reason

    @reason.setter
    def reason(self, value: str) -> None:
        self._reason = value

    def __str__(self) -> str:
        return (
            f"RightsRequest(id={self._request_id}, principal_id={self._principal_id}, "
            f"type='{self._request_type}', status='{self._status}', "
            f"request_date={self._request_date}, due_date={self._due_date}, "
            f"completed_on={self._completed_on}, reason='{self._reason}')"
        )

    def __repr__(self) -> str:
        return self.__str__()
