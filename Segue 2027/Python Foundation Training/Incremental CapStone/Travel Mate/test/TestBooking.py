import unittest
import uuid
from datetime import datetime
from decimal import Decimal

from dao.BookingServiceImpl import BookingServiceImpl
from dao.CustomerServiceImpl import CustomerServiceImpl
from dao.FlightServiceImpl import FlightServiceImpl
from dao.HotelServiceImpl import HotelServiceImpl
from dao.TourServiceImpl import TourServiceImpl
from entity.Customer import Customer
from entity.Flight import Flight
from entity.Hotel import Hotel
from entity.Tour import Tour
from exception.BookingException import BookingException
from exception.InsufficientAvailabilityException import InsufficientAvailabilityException
from util.DBConnUtil import DBConnUtil


def execute(sql, params=()):
    connection = DBConnUtil.get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(sql, params)
        connection.commit()
    finally:
        connection.close()


class TestBooking(unittest.TestCase):
    """Booking creation, pricing, availability and cancellation."""

    def setUp(self):
        tag = uuid.uuid4().hex[:8].upper()
        self.tag = tag
        self.booking_service = BookingServiceImpl()
        self.customer_service = CustomerServiceImpl()
        self.flight_service = FlightServiceImpl()
        self.hotel_service = HotelServiceImpl()
        self.tour_service = TourServiceImpl()
        self.extra_flight_ids = []

        customer = Customer(
            first_name="Booking",
            last_name="Tester",
            email=f"booking.{tag.lower()}@example.com",
            passport_number=f"B{tag[:9]}",
        )
        self.customer_id = self.customer_service.register_customer(customer)

        self.flight_id = self.flight_service.add_flight(
            Flight(
                flight_number=f"B{tag[:8]}",
                origin=f"BookingOrigin{tag}",
                destination=f"BookingDestination{tag}",
                departure_time=datetime(2030, 2, 1, 10, 0),
                seats_available=10,
                price=Decimal("1000.00"),
            )
        )
        self.hotel_id = self.hotel_service.add_hotel(
            Hotel(
                hotel_name=f"Booking Hotel {tag}",
                city=f"BookingCity{tag}",
                rooms_available=5,
                price_per_night=Decimal("500.00"),
            )
        )
        self.tour_id = self.tour_service.add_tour(
            Tour(
                tour_name=f"Booking Tour {tag}",
                city=f"BookingCity{tag}",
                slots_available=5,
                price=Decimal("300.00"),
            )
        )

    def tearDown(self):
        execute(
            "DELETE FROM Payment WHERE BookingID IN "
            "(SELECT BookingID FROM Booking WHERE CustomerID = ?)",
            self.customer_id,
        )
        execute("DELETE FROM Booking WHERE CustomerID = ?", self.customer_id)
        execute("DELETE FROM Flight WHERE FlightID = ?", self.flight_id)
        execute("DELETE FROM Hotel WHERE HotelID = ?", self.hotel_id)
        execute("DELETE FROM Tour WHERE TourID = ?", self.tour_id)
        for flight_id in self.extra_flight_ids:
            execute("DELETE FROM Flight WHERE FlightID = ?", flight_id)
        execute("DELETE FROM Customer WHERE CustomerID = ?", self.customer_id)

    def test_create_booking_reduces_availability(self):
        booking = self.booking_service.create_booking(
            self.customer_id, "Flight", self.flight_id, 2
        )

        self.assertGreater(booking.booking_id, 0)
        self.assertEqual(booking.status, "Pending")
        self.assertEqual(booking.quantity, 2)
        self.assertEqual(booking.total_amount, Decimal("2000.00"))
        self.assertEqual(
            self.flight_service.get_flight_by_id(self.flight_id).seats_available, 8
        )

    def test_hotel_total_amount_and_availability(self):
        booking = self.booking_service.create_booking(
            self.customer_id, "Hotel", self.hotel_id, quantity=2, nights=3
        )

        self.assertEqual(booking.total_amount, Decimal("3000.00"))
        self.assertEqual(booking.nights, 3)
        self.assertEqual(
            self.hotel_service.get_hotel_by_id(self.hotel_id).rooms_available, 3
        )

    def test_tour_total_amount(self):
        booking = self.booking_service.create_booking(
            self.customer_id, "Tour", self.tour_id, 2
        )
        self.assertEqual(booking.total_amount, Decimal("600.00"))
        self.assertEqual(
            self.tour_service.get_tour_by_id(self.tour_id).slots_available, 3
        )

    def test_cancel_restores_availability(self):
        booking = self.booking_service.create_booking(
            self.customer_id, "Flight", self.flight_id, 3
        )
        self.assertEqual(
            self.flight_service.get_flight_by_id(self.flight_id).seats_available, 7
        )

        self.assertTrue(self.booking_service.cancel_booking(booking.booking_id))

        self.assertEqual(
            self.flight_service.get_flight_by_id(self.flight_id).seats_available, 10
        )
        self.assertEqual(
            self.booking_service.get_booking_by_id(booking.booking_id).status,
            "Cancelled",
        )

    def test_cannot_cancel_twice(self):
        booking = self.booking_service.create_booking(
            self.customer_id, "Flight", self.flight_id, 1
        )
        self.booking_service.cancel_booking(booking.booking_id)

        with self.assertRaises(BookingException):
            self.booking_service.cancel_booking(booking.booking_id)

    def test_overbooking_is_rejected(self):
        with self.assertRaises(InsufficientAvailabilityException):
            self.booking_service.create_booking(
                self.customer_id, "Flight", self.flight_id, 11
            )

        self.assertEqual(
            self.flight_service.get_flight_by_id(self.flight_id).seats_available, 10
        )

    def test_past_flight_cannot_be_booked(self):
        past_flight = Flight(
            flight_number=f"P{self.tag[:8]}",
            origin=f"PastOrigin{self.tag}",
            destination=f"PastDestination{self.tag}",
            departure_time=datetime(2020, 1, 1, 8, 0),
            seats_available=5,
            price=Decimal("100.00"),
        )
        past_flight_id = self.flight_service.add_flight(past_flight)
        self.extra_flight_ids.append(past_flight_id)

        with self.assertRaises(BookingException):
            self.booking_service.create_booking(
                self.customer_id, "Flight", past_flight_id, 1
            )

    def test_invalid_booking_type_is_rejected(self):
        with self.assertRaises(BookingException):
            self.booking_service.create_booking(self.customer_id, "Cruise", 1, 1)

    def test_customer_with_only_cancelled_bookings_can_be_deleted(self):
        booking = self.booking_service.create_booking(
            self.customer_id, "Tour", self.tour_id, 1
        )
        self.booking_service.cancel_booking(booking.booking_id)

        self.assertTrue(self.customer_service.delete_customer(self.customer_id))
        self.customer_id = 0  # already gone; tearDown should not try again
