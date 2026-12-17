"""BR1: processing is allowed only with active, unexpired consent."""

from exception.privacy_exception import PrivacyException


class ConsentNotValidException(PrivacyException):
    """Raised when no valid consent exists for a principal and purpose."""

    def __init__(self, message: str = "Consent is not valid for this processing purpose.") -> None:
        super().__init__(message)
