import pyodbc
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from dao.IPaymentService import IPaymentService
from entity.Payment import Payment
from exception.BookingException import BookingException
from exception.DatabaseConnectionException import DatabaseConnectionException
from exception.PaymentException import PaymentException
from util.DBConnUtil import DBConnUtil

_CENT = Decimal("0.01")
_VALID_METHODS = ("Card", "UPI", "NetBanking", "Cash")


class PaymentServiceImpl(IPaymentService):
    """SQL Server implementation of payments, balances and revenue."""

    @staticmethod
    def _to_payment(row):
        return Payment(row[0], row[1], row[2], row[3], row[4])

    @staticmethod
    def _canonical_method(method):
        for valid in _VALID_METHODS:
            if valid.lower() == str(method).strip().lower():
                return valid
        raise PaymentException(
            "Payment method must be one of: Card, UPI, NetBanking, Cash."
        )

    @staticmethod
    def _to_decimal(amount):
        try:
            return Decimal(str(amount)).quantize(_CENT, ROUND_HALF_UP)
        except (InvalidOperation, ValueError, TypeError):
            raise PaymentException("Payment amount must be a valid number.")

    def make_payment(self, booking_id, amount, method):
        amount = self._to_decimal(amount)
        if amount <= 0:
            raise PaymentException("Payment amount must be greater than zero.")
        method = self._canonical_method(method)

        connection = DBConnUtil.get_connection()
        connection.autocommit = False
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT TotalAmount, Status FROM Booking "
                "WITH (UPDLOCK, ROWLOCK) WHERE BookingID = ?",
                booking_id,
            )
            row = cursor.fetchone()
            if row is None:
                raise BookingException(
                    f"Booking with ID {booking_id} was not found."
                )
            total_amount, status = row[0], row[1]
            if status == "Cancelled":
                raise PaymentException(
                    f"Booking {booking_id} is cancelled and cannot be paid."
                )

            cursor.execute(
                "SELECT COALESCE(SUM(AmountPaid), 0) FROM Payment WHERE BookingID = ?",
                booking_id,
            )
            already_paid = cursor.fetchone()[0]
            balance = Decimal(total_amount) - Decimal(already_paid)

            if balance <= 0:
                raise PaymentException(
                    f"Booking {booking_id} is already fully paid."
                )
            if amount > balance:
                raise PaymentException(
                    f"Payment of {amount} exceeds the balance due of {balance}."
                )

            cursor.execute(
                "INSERT INTO Payment (BookingID, AmountPaid, PaymentDate, Method) "
                "OUTPUT INSERTED.PaymentID, INSERTED.PaymentDate "
                "VALUES (?, ?, GETDATE(), ?)",
                booking_id,
                amount,
                method,
            )
            payment_id, payment_date = cursor.fetchone()

            if Decimal(already_paid) + amount >= Decimal(total_amount):
                cursor.execute(
                    "UPDATE Booking SET Status = 'Confirmed' WHERE BookingID = ?",
                    booking_id,
                )

            connection.commit()
            return Payment(
                payment_id=int(payment_id),
                booking_id=booking_id,
                amount_paid=amount,
                payment_date=payment_date,
                method=method,
            )
        except (BookingException, PaymentException):
            connection.rollback()
            raise
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def get_payments_by_booking(self, booking_id):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT 1 FROM Booking WHERE BookingID = ?", booking_id
            )
            if cursor.fetchone() is None:
                raise BookingException(
                    f"Booking with ID {booking_id} was not found."
                )

            cursor.execute(
                "SELECT PaymentID, BookingID, AmountPaid, PaymentDate, Method "
                "FROM Payment WHERE BookingID = ? ORDER BY PaymentDate, PaymentID",
                booking_id,
            )
            return [self._to_payment(row) for row in cursor.fetchall()]
        except BookingException:
            raise
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def get_balance_due(self, booking_id):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT TotalAmount FROM Booking WHERE BookingID = ?", booking_id
            )
            row = cursor.fetchone()
            if row is None:
                raise BookingException(
                    f"Booking with ID {booking_id} was not found."
                )
            total_amount = Decimal(row[0])

            cursor.execute(
                "SELECT COALESCE(SUM(AmountPaid), 0) FROM Payment WHERE BookingID = ?",
                booking_id,
            )
            paid = Decimal(cursor.fetchone()[0])
            return (total_amount - paid).quantize(_CENT, ROUND_HALF_UP)
        except BookingException:
            raise
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def get_total_revenue(self):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute("SELECT COALESCE(SUM(AmountPaid), 0) FROM Payment")
            return Decimal(cursor.fetchone()[0]).quantize(_CENT, ROUND_HALF_UP)
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()
