from abc import ABC, abstractmethod


class IBookingService(ABC):
    """Contract for booking lifecycle and booking reports."""

    @abstractmethod
    def create_booking(self, customer_id, booking_type, reference_id, quantity=1, nights=1):
        """Create a booking and reserve availability in one transaction."""

    @abstractmethod
    def get_booking_by_id(self, booking_id):
        """Return a Booking or raise BookingException if it does not exist."""

    @abstractmethod
    def get_bookings_by_customer(self, customer_id):
        """Return the booking history for a customer."""

    @abstractmethod
    def cancel_booking(self, booking_id):
        """Cancel a booking and restore availability. Returns True on success."""

    @abstractmethod
    def confirm_booking(self, booking_id):
        """Mark a booking Confirmed. Returns True on success."""

    @abstractmethod
    def get_all_bookings(self):
        """Return every booking."""

    @abstractmethod
    def get_bookings_by_type(self):
        """Return (booking_type, count) rows for the reports menu."""

    @abstractmethod
    def get_most_booked_destination(self):
        """Return (destination, count) or None when there are no bookings."""

    @abstractmethod
    def get_bookings_per_customer(self):
        """Return (customer_id, first_name, last_name, count) rows."""
