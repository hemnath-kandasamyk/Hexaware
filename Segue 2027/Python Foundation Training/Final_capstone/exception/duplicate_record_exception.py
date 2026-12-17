"""Raised when a unique constraint would be violated."""

from exception.privacy_exception import PrivacyException


class DuplicateRecordException(PrivacyException):
    """Raised for duplicate e-mail addresses, names or junction links."""

    def __init__(self, message: str = "A record with the same unique value already exists.") -> None:
        super().__init__(message)
