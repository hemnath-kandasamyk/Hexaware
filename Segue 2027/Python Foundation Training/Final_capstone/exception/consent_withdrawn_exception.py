"""BR2: withdrawal of consent takes effect immediately."""

from exception.privacy_exception import PrivacyException


class ConsentWithdrawnException(PrivacyException):
    """Raised when an operation needs consent that the principal withdrew."""

    def __init__(self, message: str = "Consent has been withdrawn by the data principal.") -> None:
        super().__init__(message)
