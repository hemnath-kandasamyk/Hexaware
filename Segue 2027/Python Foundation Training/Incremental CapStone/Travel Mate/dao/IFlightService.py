from abc import ABC, abstractmethod


class IFlightService(ABC):
    """Contract for flight inventory management."""

    @abstractmethod
    def add_flight(self, flight):
        """Insert a flight and return the generated flight ID."""

    @abstractmethod
    def get_flight_by_id(self, flight_id):
        """Return a Flight or raise FlightNotFoundException."""

    @abstractmethod
    def search_flights(self, origin, destination, date=None):
        """Return flights matching the route and, when given, the departure date."""

    @abstractmethod
    def get_all_flights(self):
        """Return a list of all flights."""

    @abstractmethod
    def update_seats(self, flight_id, delta):
        """Add or remove seats. Raises InsufficientAvailabilityException on overbooking."""

    @abstractmethod
    def update_flight(self, flight):
        """Update flight details. Returns True on success."""

    @abstractmethod
    def delete_flight(self, flight_id):
        """Delete a flight. Returns True on success."""
