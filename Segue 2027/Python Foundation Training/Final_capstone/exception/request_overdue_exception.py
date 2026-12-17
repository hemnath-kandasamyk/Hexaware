"""BR3: a rights request must be completed within 30 days."""

from datetime import date

from exception.privacy_exception import PrivacyException


class RequestOverdueException(PrivacyException):
    """Raised when an overdue request is worked on before being escalated."""

    def __init__(
        self,
        message: str = "The rights request is overdue and must be escalated first.",
        request_id: int | None = None,
        due_date: date | None = None,
    ) -> None:
        super().__init__(message)
        self._request_id = request_id
        self._due_date = due_date

    @property
    def request_id(self) -> int | None:
        return self._request_id

    @property
    def due_date(self) -> date | None:
        return self._due_date
