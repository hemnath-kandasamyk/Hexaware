import pyodbc

from dao.ICustomerService import ICustomerService
from entity.Customer import Customer
from exception.BookingException import BookingException
from exception.CustomerNotFoundException import CustomerNotFoundException
from exception.DatabaseConnectionException import DatabaseConnectionException
from exception.DuplicateRecordException import DuplicateRecordException
from util.DBConnUtil import DBConnUtil


class CustomerServiceImpl(ICustomerService):
    """SQL Server implementation of customer management."""

    @staticmethod
    def _to_customer(row):
        return Customer(row[0], row[1], row[2], row[3], row[4])

    def register_customer(self, customer):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT 1 FROM Customer WHERE Email = ? OR PassportNumber = ?",
                customer.email,
                customer.passport_number,
            )
            if cursor.fetchone() is not None:
                raise DuplicateRecordException(
                    "A customer with this email or passport number already exists."
                )

            cursor.execute(
                "INSERT INTO Customer (FirstName, LastName, Email, PassportNumber) "
                "OUTPUT INSERTED.CustomerID VALUES (?, ?, ?, ?)",
                customer.first_name,
                customer.last_name,
                customer.email,
                customer.passport_number,
            )
            customer_id = int(cursor.fetchone()[0])
            connection.commit()
            customer.customer_id = customer_id
            return customer_id
        except DuplicateRecordException:
            connection.rollback()
            raise
        except pyodbc.IntegrityError as error:
            connection.rollback()
            raise DuplicateRecordException(
                "A customer with this email or passport number already exists."
            ) from error
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def get_customer_by_id(self, customer_id):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT CustomerID, FirstName, LastName, Email, PassportNumber "
                "FROM Customer WHERE CustomerID = ?",
                customer_id,
            )
            row = cursor.fetchone()
            if row is None:
                raise CustomerNotFoundException(customer_id)
            return self._to_customer(row)
        except CustomerNotFoundException:
            raise
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def get_all_customers(self):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT CustomerID, FirstName, LastName, Email, PassportNumber "
                "FROM Customer ORDER BY CustomerID"
            )
            return [self._to_customer(row) for row in cursor.fetchall()]
        except pyodbc.Error as error:
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def update_customer(self, customer):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT 1 FROM Customer WHERE CustomerID = ?", customer.customer_id
            )
            if cursor.fetchone() is None:
                raise CustomerNotFoundException(customer.customer_id)

            cursor.execute(
                "SELECT 1 FROM Customer WHERE (Email = ? OR PassportNumber = ?) "
                "AND CustomerID <> ?",
                customer.email,
                customer.passport_number,
                customer.customer_id,
            )
            if cursor.fetchone() is not None:
                raise DuplicateRecordException(
                    "Another customer already uses this email or passport number."
                )

            cursor.execute(
                "UPDATE Customer SET FirstName = ?, LastName = ?, Email = ?, "
                "PassportNumber = ? WHERE CustomerID = ?",
                customer.first_name,
                customer.last_name,
                customer.email,
                customer.passport_number,
                customer.customer_id,
            )
            connection.commit()
            return cursor.rowcount > 0
        except (CustomerNotFoundException, DuplicateRecordException):
            connection.rollback()
            raise
        except pyodbc.IntegrityError as error:
            connection.rollback()
            raise DuplicateRecordException(
                "Another customer already uses this email or passport number."
            ) from error
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()

    def delete_customer(self, customer_id):
        connection = DBConnUtil.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT 1 FROM Customer WHERE CustomerID = ?", customer_id
            )
            if cursor.fetchone() is None:
                raise CustomerNotFoundException(customer_id)

            cursor.execute(
                "SELECT COUNT(*) FROM Booking WHERE CustomerID = ? AND Status <> 'Cancelled'",
                customer_id,
            )
            active_bookings = int(cursor.fetchone()[0])
            if active_bookings > 0:
                raise BookingException(
                    f"Customer {customer_id} has {active_bookings} active booking(s). "
                    "Cancel them before deleting the customer."
                )

            # Only cancelled bookings remain: remove their payments and history
            # so the customer row can be deleted without violating the FK.
            cursor.execute(
                "DELETE FROM Payment WHERE BookingID IN "
                "(SELECT BookingID FROM Booking WHERE CustomerID = ?)",
                customer_id,
            )
            cursor.execute(
                "DELETE FROM Booking WHERE CustomerID = ? AND Status = 'Cancelled'",
                customer_id,
            )
            cursor.execute("DELETE FROM Customer WHERE CustomerID = ?", customer_id)
            connection.commit()
            return True
        except (CustomerNotFoundException, BookingException):
            connection.rollback()
            raise
        except pyodbc.Error as error:
            connection.rollback()
            raise DatabaseConnectionException(f"Database error: {error}") from error
        finally:
            connection.close()
