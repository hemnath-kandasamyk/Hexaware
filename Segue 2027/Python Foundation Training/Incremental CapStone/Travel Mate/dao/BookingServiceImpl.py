import pyodbc
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

from dao.IBookingService import IBookingService
from entity.Booking import Booking
from exception.BookingException import BookingException
from exception.CustomerNotFoundException import CustomerNotFoundException
from exception.DatabaseConnectionException import DatabaseConnectionException
from exception.FlightNotFoundException import FlightNotFoundException
from exception.HotelNotFoundException import HotelNotFoundException
from exception.InsufficientAvailabilityException import InsufficientAvailabilityException
from exception.TourNotFoundException import TourNotFoundException
from util.DBConnUtil import DBConnUtil

_CENT = Decimal("0.01")
_BOOKING_COLUMNS = (
    "BookingID, CustomerID, BookingDate, BookingType, ReferenceID, "
    "Quantity, Nights, Status, TotalAmount"
)
_AVAILABILITY = {
    "Flight": ("Flight", "FlightID", "SeatsAvailable"),
    "Hotel": ("Hotel", "HotelID", "RoomsAvailable"),
    "Tour": ("Tour", "TourID", "SlotsAvailable"),
}


class BookingServiceImpl(IBookingService):
    """SQL Server implementation of booking creation, cancellation and reports."""

    @staticmethod
    def _to_booking(row):
        return Booking(
            booking_id=row[0],
            customer_id=row[1],
            booking_date=row[2],
            booking_type=row[3],
            reference_id=row[4],
            quantity=row[5],
            nights=row[6],
            status=row[7],
            total_amount=row[8],
        )

    @staticmethod
    def _normalise_type(booking_type):
        value = str(booking_type).strip().capitalize()
        if value not in _AVAILABILITY:
            raise BookingException("BookingType must be one of Flight, Hotel or Tour.")
        return value

    def create_booking(self, customer_id, booking_type, reference_id, quantity=1, nights=1):
        booking_type = self._normalise_type(booking_type)
        try:
            quantity = int(quantity)
            nights = int(nights)
        except (TypeError, ValueError):
            raise BookingException("Quantity and nights must be whole numbers.")

        if quantity < 1:
            raise BookingException("Quantity must be at least 1.")
        if nights < 1:
            raise BookingException("Nights must be at least 1.")
        if booking_type != "Hotel":
            nights = 1

        connection = DBConnUtil.get_connection()
        connection.autocommit = False
        try:
            cursor = connection.cursor()

            cursor.execute(
                "SELECT 1 FROM Customer WHERE CustomerID = ?", customer_id
            )
            if cursor.fetchone() is None:
                raise CustomerNotFoundException(customer_id)

            booked_at = datetime.now()

            if booking_type == "Flight":
                cursor.execute(
                    "SELECT Price, SeatsAvailable, DepartureTime FROM Flight "
                    "WITH (UPDLOCK, ROWLOCK) WHERE FlightID = ?",
                    reference_id,
                )
                row = cursor.fetchone()
                if row is None:
                    raise FlightNotFoundException(reference_id)
                price, available, departure_time = row[0], int(row[1]), row[2]
                if departure_time <= booked_at:
                    raise BookingException(
                        "This flight has already departed and cannot be booked."
                    )
                if available < quantity:
                    raise InsufficientAvailabilityException(
                        f"Only {available} seat(s) left on this flight; "
                        f"{quantity} requested."
                    )
                total = (Decimal(price) * quantity).quantize(_CENT, ROUND_HALF_UP)
                cursor.execute(
                    "UPDATE Flight SET SeatsAvailable = SeatsAvailable - ? "
                    "WHERE FlightID = ?",
                    quantity,
                    reference_id,
                )
            elif booking_type == "Hotel":
                cursor.execute(
                    "SELECT PricePerNight, RoomsAvailable FROM Hotel "
                    "WITH (UPDLOCK, ROWLOCK) WHERE HotelID = ?",
                    reference_id,
                )
                row = cursor.fetchone()
                if row is None:
                    raise HotelNotFoundException(reference_id)
                price, available = row[0], int(row[1])
                if available < quantity:
                    raise InsufficientAvailabilityException(
                        f"Only {available} room(s) left at this hotel; "
                        f"{quantity} requested."
                    )
                total = (Decimal(price) * nights * quantity).quantize(
                    _CENT, ROUND_HALF_UP
                )
                cursor.execute(
                    "UPDATE Hotel SET RoomsAvailable = RoomsAvailable - ? "
                    "WHERE HotelID = ?",
                    quantity,
                    reference_id,
                )
            else:  # Tour
                cursor.execute(
                    "SELECT Price, SlotsAvailable FROM Tour "
                    "WITH (UPDLOCK, ROWLOCK) WHERE TourID = ?",
                    reference_id,
                )
                row = cursor.fetchone()
                if row is None:
                    raise TourNotFoundException(reference_id)
                price, available = row[0], int(row[1])
                if available < quantity:
                    raise InsufficientAvailabilityException(
                        f"Only {available} slot(s) left on this tour; "
                        f"{quantity} requested."
                    )
                total = (Decimal(price) * quantity).quantize(_CENT, ROUND_HALF_UP)
                cursor.execute(
                    "UPDATE Tour SET SlotsAvailable = SlotsAvailable - ? "
                    "WHERE TourID = ?",
                    quantity,
                    reference_id,
                )

            cursor.execute(
                "INSERT INTO Booking (CustomerID, BookingDate, BookingType, ReferenceID, "
                "Quantity, Nights, Status, TotalAmount) "
                "OUTPUT INSERTED.BookingID VALUES (?, ?, ?, ?, ?, ?, 'Pending', ?)",
                customer_id,
                booked_at,
                booking_type,
                reference_id,
                quantity,
                nights,
                total,
            )
            booking_id = int(cursor.fetchone()[0])
            connection.commit()

            return Booking(
                booking_id=booking_id,
                customer_id=customer_id,
                booking_date=booked_at,
                booking_type=booking_type,
                reference_id=reference_id,
                quantity=quantity,
                nights=nights,
                status="Pending",
                total_amount=total,
            )
        except (
            CustomerNotFoundException,
            FlightNotFoundException,
            HotelNotFoundException,
            TourNotFoundException,
            BookingException,
            InsufficientAvailabilityException,
            DatabaseConnectionException,
        ):
            connection.rollback()
            raise
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def get_booking_by_id(self, booking_id):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                f"SELECT {_BOOKING_COLUMNS} FROM Booking WHERE BookingID = ?",
                booking_id,
            )
            row = cursor.fetchone()
            if row is None:
                raise BookingException(
                    f"Booking with ID {booking_id} was not found."
                )
            return self._to_booking(row)
        except BookingException:
            raise
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def get_bookings_by_customer(self, customer_id):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT 1 FROM Customer WHERE CustomerID = ?", customer_id
            )
            if cursor.fetchone() is None:
                raise CustomerNotFoundException(customer_id)

            cursor.execute(
                f"SELECT {_BOOKING_COLUMNS} FROM Booking "
                "WHERE CustomerID = ? ORDER BY BookingDate",
                customer_id,
            )
            return [self._to_booking(row) for row in cursor.fetchall()]
        except CustomerNotFoundException:
            raise
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def cancel_booking(self, booking_id):
        connection = DBConnUtil.get_connection()
        connection.autocommit = False
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT BookingType, ReferenceID, Status, Quantity FROM Booking "
                "WITH (UPDLOCK, ROWLOCK) WHERE BookingID = ?",
                booking_id,
            )
            row = cursor.fetchone()
            if row is None:
                raise BookingException(
                    f"Booking with ID {booking_id} was not found."
                )

            booking_type, reference_id, status, quantity = row[0], row[1], row[2], int(row[3])
            if status == "Cancelled":
                raise BookingException(
                    f"Booking {booking_id} is already cancelled."
                )

            table, id_column, availability_column = _AVAILABILITY[booking_type]
            cursor.execute(
                f"UPDATE {table} SET {availability_column} = {availability_column} + ? "
                f"WHERE {id_column} = ?",
                quantity,
                reference_id,
            )
            cursor.execute(
                "UPDATE Booking SET Status = 'Cancelled' WHERE BookingID = ?",
                booking_id,
            )
            connection.commit()
            return True
        except BookingException:
            connection.rollback()
            raise
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def confirm_booking(self, booking_id):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT Status FROM Booking WHERE BookingID = ?", booking_id
            )
            row = cursor.fetchone()
            if row is None:
                raise BookingException(
                    f"Booking with ID {booking_id} was not found."
                )
            if row[0] == "Cancelled":
                raise BookingException(
                    f"Booking {booking_id} is cancelled and cannot be confirmed."
                )

            cursor.execute(
                "UPDATE Booking SET Status = 'Confirmed' WHERE BookingID = ?",
                booking_id,
            )
            connection.commit()
            return True
        except BookingException:
            connection.rollback()
            raise
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def get_all_bookings(self):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                f"SELECT {_BOOKING_COLUMNS} FROM Booking ORDER BY BookingID"
            )
            return [self._to_booking(row) for row in cursor.fetchall()]
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def get_bookings_by_type(self):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT BookingType, COUNT(*) FROM Booking "
                "GROUP BY BookingType ORDER BY BookingType"
            )
            return [(row[0], int(row[1])) for row in cursor.fetchall()]
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def get_most_booked_destination(self):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT TOP 1 Destination, COUNT(*) AS BookingCount FROM ("
                "  SELECT f.Destination AS Destination FROM Booking b "
                "  JOIN Flight f ON b.BookingType = 'Flight' AND b.ReferenceID = f.FlightID "
                "  UNION ALL "
                "  SELECT h.City AS Destination FROM Booking b "
                "  JOIN Hotel h ON b.BookingType = 'Hotel' AND b.ReferenceID = h.HotelID "
                "  UNION ALL "
                "  SELECT t.City AS Destination FROM Booking b "
                "  JOIN Tour t ON b.BookingType = 'Tour' AND b.ReferenceID = t.TourID "
                ") destinations GROUP BY Destination "
                "ORDER BY COUNT(*) DESC, Destination"
            )
            row = cursor.fetchone()
            if row is None:
                return None
            return row[0], int(row[1])
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def get_bookings_per_customer(self):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT c.CustomerID, c.FirstName, c.LastName, COUNT(b.BookingID) "
                "FROM Customer c LEFT JOIN Booking b ON b.CustomerID = c.CustomerID "
                "GROUP BY c.CustomerID, c.FirstName, c.LastName "
                "ORDER BY COUNT(b.BookingID) DESC, c.CustomerID"
            )
            return [
                (row[0], row[1], row[2], int(row[3])) for row in cursor.fetchall()
            ]
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()
