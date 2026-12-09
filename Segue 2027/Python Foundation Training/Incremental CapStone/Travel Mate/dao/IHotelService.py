from abc import ABC, abstractmethod


class IHotelService(ABC):
    """Contract for hotel inventory management."""

    @abstractmethod
    def add_hotel(self, hotel):
        """Insert a hotel and return the generated hotel ID."""

    @abstractmethod
    def get_hotel_by_id(self, hotel_id):
        """Return a Hotel or raise HotelNotFoundException."""

    @abstractmethod
    def search_hotels_by_city(self, city):
        """Return hotels in the given city."""

    @abstractmethod
    def get_all_hotels(self):
        """Return a list of all hotels."""

    @abstractmethod
    def update_rooms(self, hotel_id, delta):
        """Add or remove rooms. Raises InsufficientAvailabilityException on overbooking."""

    @abstractmethod
    def update_hotel(self, hotel):
        """Update hotel details. Returns True on success."""

    @abstractmethod
    def delete_hotel(self, hotel_id):
        """Delete a hotel. Returns True on success."""
