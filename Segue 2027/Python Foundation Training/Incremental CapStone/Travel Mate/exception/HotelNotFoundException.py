class HotelNotFoundException(Exception):
    """Raised when a hotel ID does not exist."""

    def __init__(self, hotel_id):
        super().__init__(f"Hotel with ID {hotel_id} was not found.")
        self.hotel_id = hotel_id
