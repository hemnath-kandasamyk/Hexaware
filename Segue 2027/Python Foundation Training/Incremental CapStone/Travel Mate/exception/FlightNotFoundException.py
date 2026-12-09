class FlightNotFoundException(Exception):
    """Raised when a flight ID does not exist."""

    def __init__(self, flight_id):
        super().__init__(f"Flight with ID {flight_id} was not found.")
        self.flight_id = flight_id
