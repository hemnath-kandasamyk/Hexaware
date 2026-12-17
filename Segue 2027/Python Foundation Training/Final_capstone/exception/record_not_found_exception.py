"""Raised when a supplied identifier does not exist."""

from exception.privacy_exception import PrivacyException


class RecordNotFoundException(PrivacyException):
    """Raised for unknown principals, purposes, categories, consents or requests."""

    def __init__(
        self,
        message: str = "The requested record was not found.",
        entity: str = "",
        record_id: int | None = None,
    ) -> None:
        super().__init__(message)
        self._entity = entity
        self._record_id = record_id

    @property
    def entity(self) -> str:
        return self._entity

    @property
    def record_id(self) -> int | None:
        return self._record_id
