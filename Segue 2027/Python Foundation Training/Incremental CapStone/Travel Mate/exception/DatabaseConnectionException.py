class DatabaseConnectionException(Exception):
    """Raised when the database cannot be reached or configured."""

    def __init__(self, message="Could not connect to the database."):
        super().__init__(message)
