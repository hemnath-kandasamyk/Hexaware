"""Base class for every user-defined exception in the application."""


class PrivacyException(Exception):
    """Base exception; catching it handles every privacy-domain failure."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self._message = message

    @property
    def message(self) -> str:
        return self._message

    def __str__(self) -> str:
        return self._message
