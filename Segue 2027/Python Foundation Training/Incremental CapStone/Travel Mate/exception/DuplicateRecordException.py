class DuplicateRecordException(Exception):
    """Raised when a unique value (email, passport number, flight number) already exists."""

    def __init__(self, message="A record with the same unique value already exists."):
        super().__init__(message)
