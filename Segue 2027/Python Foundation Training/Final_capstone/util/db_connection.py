"""SQL Server connection helper built on ``pyodbc``.

A single connection string is assembled from the settings file. No credentials
are hard-coded here.
"""

from __future__ import annotations

from util.property_reader import PropertyReader


class DatabaseConnection:
    """Creates SQL Server connections from the settings file."""

    def __init__(self, settings: PropertyReader) -> None:
        self._settings = settings
        self._last_error = ""

    @property
    def last_error(self) -> str:
        return self._last_error

    def build_connection_string(self) -> str:
        driver = self._settings.get("db.driver", "ODBC Driver 18 for SQL Server")
        server = self._settings.get("db.server", "localhost")
        database = self._settings.get("db.database", "privacy_consent_db")
        integrated = self._settings.get_bool("db.integrated_security", False)
        encrypt = self._settings.get("db.encrypt", "yes")
        trust_cert = self._settings.get("db.trust_server_certificate", "yes")

        parts = [
            f"DRIVER={{{driver}}}",
            f"SERVER={server}",
            f"DATABASE={database}",
            f"Encrypt={encrypt}",
            f"TrustServerCertificate={trust_cert}",
        ]
        if integrated:
            parts.append("Trusted_Connection=yes")
        else:
            user = self._settings.get("db.user", "")
            password = self._settings.get("db.password", "")
            parts.append(f"UID={user}")
            parts.append(f"PWD={password}")
        return ";".join(parts) + ";"

    def connect(self):
        """Open a connection. Raises ``ConnectionError`` with a friendly message."""
        try:
            import pyodbc
        except ImportError as exc:
            raise ConnectionError(
                "pyodbc is not installed. Run: pip install -r requirements.txt"
            ) from exc

        try:
            connection = pyodbc.connect(
                self.build_connection_string(),
                autocommit=False,
                timeout=self._settings.get_int("db.connection_timeout", 5),
            )
            self._last_error = ""
            return connection
        except Exception as exc:  # pyodbc.Error and network errors
            self._last_error = str(exc)
            raise ConnectionError(
                "Could not connect to SQL Server. Check config/db.properties and that "
                "the SQL scripts have been run. Details: " + str(exc)
            ) from exc

    def test_connection(self) -> bool:
        try:
            connection = self.connect()
        except ConnectionError:
            return False
        try:
            cursor = connection.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            cursor.close()
            connection.close()
            return True
        except Exception as exc:
            self._last_error = str(exc)
            return False
