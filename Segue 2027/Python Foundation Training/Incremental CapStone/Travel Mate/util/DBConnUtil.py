"""Creates pyodbc connections using the connection string from PropertyUtil."""

import pyodbc

from exception.DatabaseConnectionException import DatabaseConnectionException
from util.PropertyUtil import PropertyUtil


class DBConnUtil:
    """Central place for obtaining database connections."""

    @staticmethod
    def get_connection():
        try:
            connection_string = PropertyUtil.get_property_string()
            return pyodbc.connect(connection_string, timeout=10)
        except DatabaseConnectionException:
            raise
        except pyodbc.Error as error:
            raise DatabaseConnectionException(
                f"Unable to connect to the database: {error}"
            ) from error
