"""Raised when input or a requested state change is not acceptable."""

from exception.privacy_exception import PrivacyException


class InvalidDataException(PrivacyException):
    """Raised for invalid dates, values, statuses and transitions."""

    def __init__(self, message: str = "The supplied data is not valid.") -> None:
        super().__init__(message)
