import pyodbc

from dao.IFlightService import IFlightService
from entity.Flight import Flight
from exception.DatabaseConnectionException import DatabaseConnectionException
from exception.DuplicateRecordException import DuplicateRecordException
from exception.FlightNotFoundException import FlightNotFoundException
from exception.InsufficientAvailabilityException import InsufficientAvailabilityException
from util.DBConnUtil import DBConnUtil


class FlightServiceImpl(IFlightService):
    """SQL Server implementation of flight inventory management."""

    @staticmethod
    def _to_flight(row):
        return Flight(row[0], row[1], row[2], row[3], row[4], row[5], row[6])

    def add_flight(self, flight):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT 1 FROM Flight WHERE FlightNumber = ?", flight.flight_number
            )
            if cursor.fetchone() is not None:
                raise DuplicateRecordException(
                    f"A flight with number {flight.flight_number} already exists."
                )

            cursor.execute(
                "INSERT INTO Flight (FlightNumber, Origin, Destination, DepartureTime, "
                "SeatsAvailable, Price) OUTPUT INSERTED.FlightID VALUES (?, ?, ?, ?, ?, ?)",
                flight.flight_number,
                flight.origin,
                flight.destination,
                flight.departure_time,
                flight.seats_available,
                flight.price,
            )
            flight_id = int(cursor.fetchone()[0])
            connection.commit()
            flight.flight_id = flight_id
            return flight_id
        except DuplicateRecordException:
            connection.rollback()
            raise
        except pyodbc.IntegrityError as error:
            connection.rollback()
            raise DuplicateRecordException(
                f"A flight with number {flight.flight_number} already exists."
            ) from error
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def get_flight_by_id(self, flight_id):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT FlightID, FlightNumber, Origin, Destination, DepartureTime, "
                "SeatsAvailable, Price FROM Flight WHERE FlightID = ?",
                flight_id,
            )
            row = cursor.fetchone()
            if row is None:
                raise FlightNotFoundException(flight_id)
            return self._to_flight(row)
        except FlightNotFoundException:
            raise
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def search_flights(self, origin, destination, date=None):
        query = (
            "SELECT FlightID, FlightNumber, Origin, Destination, DepartureTime, "
            "SeatsAvailable, Price FROM Flight WHERE Origin = ? AND Destination = ?"
        )
        parameters = [origin, destination]
        if date is not None and str(date).strip() != "":
            if hasattr(date, "date") and not isinstance(date, str):
                date = date.date()
            query += " AND CAST(DepartureTime AS DATE) = ?"
            parameters.append(date)
        query += " ORDER BY DepartureTime"

        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(query, *parameters)
            return [self._to_flight(row) for row in cursor.fetchall()]
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def get_all_flights(self):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT FlightID, FlightNumber, Origin, Destination, DepartureTime, "
                "SeatsAvailable, Price FROM Flight ORDER BY FlightID"
            )
            return [self._to_flight(row) for row in cursor.fetchall()]
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def update_seats(self, flight_id, delta):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE Flight SET SeatsAvailable = SeatsAvailable + ? "
                "WHERE FlightID = ? AND SeatsAvailable + ? >= 0",
                delta,
                flight_id,
                delta,
            )
            if cursor.rowcount == 0:
                cursor.execute(
                    "SELECT SeatsAvailable FROM Flight WHERE FlightID = ?", flight_id
                )
                row = cursor.fetchone()
                if row is None:
                    raise FlightNotFoundException(flight_id)
                connection.rollback()
                raise InsufficientAvailabilityException(
                    f"Only {row[0]} seat(s) available on flight {flight_id}."
                )
            connection.commit()
            return True
        except (FlightNotFoundException, InsufficientAvailabilityException):
            connection.rollback()
            raise
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def update_flight(self, flight):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT 1 FROM Flight WHERE FlightID = ?", flight.flight_id
            )
            if cursor.fetchone() is None:
                raise FlightNotFoundException(flight.flight_id)

            cursor.execute(
                "UPDATE Flight SET FlightNumber = ?, Origin = ?, Destination = ?, "
                "DepartureTime = ?, SeatsAvailable = ?, Price = ? WHERE FlightID = ?",
                flight.flight_number,
                flight.origin,
                flight.destination,
                flight.departure_time,
                flight.seats_available,
                flight.price,
                flight.flight_id,
            )
            connection.commit()
            return cursor.rowcount > 0
        except FlightNotFoundException:
            connection.rollback()
            raise
        except pyodbc.IntegrityError as error:
            connection.rollback()
            raise DuplicateRecordException(
                f"A flight with number {flight.flight_number} already exists."
            ) from error
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def delete_flight(self, flight_id):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT 1 FROM Flight WHERE FlightID = ?", flight_id
            )
            if cursor.fetchone() is None:
                raise FlightNotFoundException(flight_id)
            cursor.execute("DELETE FROM Flight WHERE FlightID = ?", flight_id)
            connection.commit()
            return True
        except FlightNotFoundException:
            connection.rollback()
            raise
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()
