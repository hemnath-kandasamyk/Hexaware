import unittest
import uuid
from datetime import datetime
from decimal import Decimal

from dao.FlightServiceImpl import FlightServiceImpl
from entity.Flight import Flight
from exception.FlightNotFoundException import FlightNotFoundException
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


class TestFlight(unittest.TestCase):
    """Flight CRUD, search and seat adjustment rules."""

    def setUp(self):
        tag = uuid.uuid4().hex[:8].upper()
        self.service = FlightServiceImpl()
        self.flight = Flight(
            flight_number=f"T{tag}",
            origin=f"TestOrigin{tag}",
            destination=f"TestDestination{tag}",
            departure_time=datetime(2030, 1, 15, 9, 30),
            seats_available=10,
            price=Decimal("1000.00"),
        )
        self.flight_id = self.service.add_flight(self.flight)

    def test_add_and_get_flight(self):
        self.assertGreater(self.flight_id, 0)
        loaded = self.service.get_flight_by_id(self.flight_id)
        self.assertEqual(loaded.flight_number, self.flight.flight_number)
        self.assertEqual(loaded.seats_available, 10)

    def test_search_by_route_and_date(self):
        results = self.service.search_flights(
            self.flight.origin, self.flight.destination, "2030-01-15"
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].flight_id, self.flight_id)

    def test_unknown_flight_raises(self):
        with self.assertRaises(FlightNotFoundException):
            self.service.get_flight_by_id(987654321)

    def test_update_seats(self):
        self.assertTrue(self.service.update_seats(self.flight_id, -3))
        self.assertEqual(self.service.get_flight_by_id(self.flight_id).seats_available, 7)

        self.assertTrue(self.service.update_seats(self.flight_id, 2))
        self.assertEqual(self.service.get_flight_by_id(self.flight_id).seats_available, 9)

    def test_update_seats_cannot_go_negative(self):
        with self.assertRaises(InsufficientAvailabilityException):
            self.service.update_seats(self.flight_id, -11)
        self.assertEqual(self.service.get_flight_by_id(self.flight_id).seats_available, 10)

    def test_delete_flight(self):
        self.assertTrue(self.service.delete_flight(self.flight_id))
        with self.assertRaises(FlightNotFoundException):
            self.service.get_flight_by_id(self.flight_id)
        # Already deleted; avoid touching it again in tearDown.
        self.flight_id = 0

    def tearDown(self):
        if getattr(self, "flight_id", 0):
            execute("DELETE FROM Flight WHERE FlightID = ?", self.flight_id)
