class BookingException(Exception):
    """Raised for booking problems such as missing, cancelled or invalid bookings."""

    def __init__(self, message="The booking request could not be completed."):
        super().__init__(message)
