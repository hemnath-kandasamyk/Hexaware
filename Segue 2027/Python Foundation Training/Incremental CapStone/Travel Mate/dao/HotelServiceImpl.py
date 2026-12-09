import pyodbc

from dao.IHotelService import IHotelService
from entity.Hotel import Hotel
from exception.DatabaseConnectionException import DatabaseConnectionException
from exception.HotelNotFoundException import HotelNotFoundException
from exception.InsufficientAvailabilityException import InsufficientAvailabilityException
from util.DBConnUtil import DBConnUtil


class HotelServiceImpl(IHotelService):
    """SQL Server implementation of hotel inventory management."""

    @staticmethod
    def _to_hotel(row):
        return Hotel(row[0], row[1], row[2], row[3], row[4])

    def add_hotel(self, hotel):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO Hotel (HotelName, City, RoomsAvailable, PricePerNight) "
                "OUTPUT INSERTED.HotelID VALUES (?, ?, ?, ?)",
                hotel.hotel_name,
                hotel.city,
                hotel.rooms_available,
                hotel.price_per_night,
            )
            hotel_id = int(cursor.fetchone()[0])
            connection.commit()
            hotel.hotel_id = hotel_id
            return hotel_id
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def get_hotel_by_id(self, hotel_id):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT HotelID, HotelName, City, RoomsAvailable, PricePerNight "
                "FROM Hotel WHERE HotelID = ?",
                hotel_id,
            )
            row = cursor.fetchone()
            if row is None:
                raise HotelNotFoundException(hotel_id)
            return self._to_hotel(row)
        except HotelNotFoundException:
            raise
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def search_hotels_by_city(self, city):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT HotelID, HotelName, City, RoomsAvailable, PricePerNight "
                "FROM Hotel WHERE City = ? ORDER BY HotelName",
                city,
            )
            return [self._to_hotel(row) for row in cursor.fetchall()]
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def get_all_hotels(self):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT HotelID, HotelName, City, RoomsAvailable, PricePerNight "
                "FROM Hotel ORDER BY HotelID"
            )
            return [self._to_hotel(row) for row in cursor.fetchall()]
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def update_rooms(self, hotel_id, delta):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE Hotel SET RoomsAvailable = RoomsAvailable + ? "
                "WHERE HotelID = ? AND RoomsAvailable + ? >= 0",
                delta,
                hotel_id,
                delta,
            )
            if cursor.rowcount == 0:
                cursor.execute(
                    "SELECT RoomsAvailable FROM Hotel WHERE HotelID = ?", hotel_id
                )
                row = cursor.fetchone()
                if row is None:
                    raise HotelNotFoundException(hotel_id)
                connection.rollback()
                raise InsufficientAvailabilityException(
                    f"Only {row[0]} room(s) available at hotel {hotel_id}."
                )
            connection.commit()
            return True
        except (HotelNotFoundException, InsufficientAvailabilityException):
            connection.rollback()
            raise
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def update_hotel(self, hotel):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT 1 FROM Hotel WHERE HotelID = ?", hotel.hotel_id
            )
            if cursor.fetchone() is None:
                raise HotelNotFoundException(hotel.hotel_id)

            cursor.execute(
                "UPDATE Hotel SET HotelName = ?, City = ?, RoomsAvailable = ?, "
                "PricePerNight = ? WHERE HotelID = ?",
                hotel.hotel_name,
                hotel.city,
                hotel.rooms_available,
                hotel.price_per_night,
                hotel.hotel_id,
            )
            connection.commit()
            return cursor.rowcount > 0
        except HotelNotFoundException:
            connection.rollback()
            raise
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def delete_hotel(self, hotel_id):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT 1 FROM Hotel WHERE HotelID = ?", hotel_id
            )
            if cursor.fetchone() is None:
                raise HotelNotFoundException(hotel_id)
            cursor.execute("DELETE FROM Hotel WHERE HotelID = ?", hotel_id)
            connection.commit()
            return True
        except HotelNotFoundException:
            connection.rollback()
            raise
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()
