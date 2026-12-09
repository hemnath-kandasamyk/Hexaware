class TourNotFoundException(Exception):
    """Raised when a tour ID does not exist."""

    def __init__(self, tour_id):
        super().__init__(f"Tour with ID {tour_id} was not found.")
        self.tour_id = tour_id
