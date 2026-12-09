class InsufficientAvailabilityException(Exception):
    """Raised when there are not enough seats, rooms or slots left."""

    def __init__(self, message="Not enough availability for the selected item."):
        super().__init__(message)
