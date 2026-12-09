import unittest
import uuid
from datetime import datetime
from decimal import Decimal

from dao.BookingServiceImpl import BookingServiceImpl
from dao.CustomerServiceImpl import CustomerServiceImpl
from dao.FlightServiceImpl import FlightServiceImpl
from dao.PaymentServiceImpl import PaymentServiceImpl
from entity.Customer import Customer
from entity.Flight import Flight
from exception.PaymentException import PaymentException
from util.DBConnUtil import DBConnUtil


def execute(sql, params=()):
    connection = DBConnUtil.get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(sql, params)
        connection.commit()
    finally:
        connection.close()


class TestPayment(unittest.TestCase):
    """Partial payments, auto-confirmation, overpayment and cancelled bookings."""

    def setUp(self):
        tag = uuid.uuid4().hex[:8].upper()
        self.customer_service = CustomerServiceImpl()
        self.flight_service = FlightServiceImpl()
        self.booking_service = BookingServiceImpl()
        self.payment_service = PaymentServiceImpl()

        customer = Customer(
            first_name="Payment",
            last_name="Tester",
            email=f"payment.{tag.lower()}@example.com",
            passport_number=f"Y{tag[:9]}",
        )
        self.customer_id = self.customer_service.register_customer(customer)

        self.flight_id = self.flight_service.add_flight(
            Flight(
                flight_number=f"Y{tag[:8]}",
                origin=f"PaymentOrigin{tag}",
                destination=f"PaymentDestination{tag}",
                departure_time=datetime(2030, 3, 1, 12, 0),
                seats_available=5,
                price=Decimal("1000.00"),
            )
        )

        self.booking = self.booking_service.create_booking(
            self.customer_id, "Flight", self.flight_id, 1
        )

    def tearDown(self):
        execute(
            "DELETE FROM Payment WHERE BookingID IN "
            "(SELECT BookingID FROM Booking WHERE CustomerID = ?)",
            self.customer_id,
        )
        execute("DELETE FROM Booking WHERE CustomerID = ?", self.customer_id)
        execute("DELETE FROM Flight WHERE FlightID = ?", self.flight_id)
        execute("DELETE FROM Customer WHERE CustomerID = ?", self.customer_id)

    def test_partial_payment_keeps_booking_pending(self):
        payment = self.payment_service.make_payment(
            self.booking.booking_id, Decimal("400.00"), "Card"
        )

        self.assertGreater(payment.payment_id, 0)
        self.assertEqual(payment.amount_paid, Decimal("400.00"))
        self.assertEqual(
            self.booking_service.get_booking_by_id(self.booking.booking_id).status,
            "Pending",
        )
        self.assertEqual(
            self.payment_service.get_balance_due(self.booking.booking_id),
            Decimal("600.00"),
        )

    def test_full_payment_confirms_booking(self):
        self.payment_service.make_payment(
            self.booking.booking_id, Decimal("1000.00"), "UPI"
        )

        self.assertEqual(
            self.booking_service.get_booking_by_id(self.booking.booking_id).status,
            "Confirmed",
        )
        self.assertEqual(
            self.payment_service.get_balance_due(self.booking.booking_id),
            Decimal("0.00"),
        )

    def test_overpayment_is_rejected(self):
        with self.assertRaises(PaymentException):
            self.payment_service.make_payment(
                self.booking.booking_id, Decimal("1500.00"), "Card"
            )

        self.assertEqual(
            self.payment_service.get_balance_due(self.booking.booking_id),
            Decimal("1000.00"),
        )

    def test_payment_on_cancelled_booking_is_rejected(self):
        self.booking_service.cancel_booking(self.booking.booking_id)

        with self.assertRaises(PaymentException):
            self.payment_service.make_payment(
                self.booking.booking_id, Decimal("100.00"), "Cash"
            )

    def test_invalid_payment_method_is_rejected(self):
        with self.assertRaises(PaymentException):
            self.payment_service.make_payment(
                self.booking.booking_id, Decimal("100.00"), "Bitcoin"
            )

    def test_total_revenue_includes_payment(self):
        self.payment_service.make_payment(
            self.booking.booking_id, Decimal("250.00"), "NetBanking"
        )
        self.assertGreaterEqual(
            self.payment_service.get_total_revenue(), Decimal("250.00")
        )
