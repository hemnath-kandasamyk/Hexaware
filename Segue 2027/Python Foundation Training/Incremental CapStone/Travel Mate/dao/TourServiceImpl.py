import pyodbc

from dao.ITourService import ITourService
from entity.Tour import Tour
from exception.DatabaseConnectionException import DatabaseConnectionException
from exception.InsufficientAvailabilityException import InsufficientAvailabilityException
from exception.TourNotFoundException import TourNotFoundException
from util.DBConnUtil import DBConnUtil


class TourServiceImpl(ITourService):
    """SQL Server implementation of tour inventory management."""

    @staticmethod
    def _to_tour(row):
        return Tour(row[0], row[1], row[2], row[3], row[4])

    def add_tour(self, tour):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO Tour (TourName, City, SlotsAvailable, Price) "
                "OUTPUT INSERTED.TourID VALUES (?, ?, ?, ?)",
                tour.tour_name,
                tour.city,
                tour.slots_available,
                tour.price,
            )
            tour_id = int(cursor.fetchone()[0])
            connection.commit()
            tour.tour_id = tour_id
            return tour_id
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def get_tour_by_id(self, tour_id):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT TourID, TourName, City, SlotsAvailable, Price "
                "FROM Tour WHERE TourID = ?",
                tour_id,
            )
            row = cursor.fetchone()
            if row is None:
                raise TourNotFoundException(tour_id)
            return self._to_tour(row)
        except TourNotFoundException:
            raise
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def search_tours_by_city(self, city):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT TourID, TourName, City, SlotsAvailable, Price "
                "FROM Tour WHERE City = ? ORDER BY TourName",
                city,
            )
            return [self._to_tour(row) for row in cursor.fetchall()]
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def get_all_tours(self):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT TourID, TourName, City, SlotsAvailable, Price "
                "FROM Tour ORDER BY TourID"
            )
            return [self._to_tour(row) for row in cursor.fetchall()]
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def update_slots(self, tour_id, delta):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE Tour SET SlotsAvailable = SlotsAvailable + ? "
                "WHERE TourID = ? AND SlotsAvailable + ? >= 0",
                delta,
                tour_id,
                delta,
            )
            if cursor.rowcount == 0:
                cursor.execute(
                    "SELECT SlotsAvailable FROM Tour WHERE TourID = ?", tour_id
                )
                row = cursor.fetchone()
                if row is None:
                    raise TourNotFoundException(tour_id)
                connection.rollback()
                raise InsufficientAvailabilityException(
                    f"Only {row[0]} slot(s) available on tour {tour_id}."
                )
            connection.commit()
            return True
        except (TourNotFoundException, InsufficientAvailabilityException):
            connection.rollback()
            raise
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def update_tour(self, tour):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT 1 FROM Tour WHERE TourID = ?", tour.tour_id
            )
            if cursor.fetchone() is None:
                raise TourNotFoundException(tour.tour_id)

            cursor.execute(
                "UPDATE Tour SET TourName = ?, City = ?, SlotsAvailable = ?, "
                "Price = ? WHERE TourID = ?",
                tour.tour_name,
                tour.city,
                tour.slots_available,
                tour.price,
                tour.tour_id,
            )
            connection.commit()
            return cursor.rowcount > 0
        except TourNotFoundException:
            connection.rollback()
            raise
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def delete_tour(self, tour_id):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT 1 FROM Tour WHERE TourID = ?", tour_id
            )
            if cursor.fetchone() is None:
                raise TourNotFoundException(tour_id)
            cursor.execute("DELETE FROM Tour WHERE TourID = ?", tour_id)
            connection.commit()
            return True
        except TourNotFoundException:
            connection.rollback()
            raise
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()
