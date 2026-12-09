from abc import ABC, abstractmethod


class ITourService(ABC):
    """Contract for tour inventory management."""

    @abstractmethod
    def add_tour(self, tour):
        """Insert a tour and return the generated tour ID."""

    @abstractmethod
    def get_tour_by_id(self, tour_id):
        """Return a Tour or raise TourNotFoundException."""

    @abstractmethod
    def search_tours_by_city(self, city):
        """Return tours in the given city."""

    @abstractmethod
    def get_all_tours(self):
        """Return a list of all tours."""

    @abstractmethod
    def update_slots(self, tour_id, delta):
        """Add or remove slots. Raises InsufficientAvailabilityException on overbooking."""

    @abstractmethod
    def update_tour(self, tour):
        """Update tour details. Returns True on success."""

    @abstractmethod
    def delete_tour(self, tour_id):
        """Delete a tour. Returns True on success."""
