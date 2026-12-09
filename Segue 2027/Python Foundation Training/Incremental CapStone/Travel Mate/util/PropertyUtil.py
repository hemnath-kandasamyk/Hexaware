"""Reads db.properties and builds an ODBC connection string."""

import configparser
from pathlib import Path

from exception.DatabaseConnectionException import DatabaseConnectionException

_DEFAULT_FILE = Path(__file__).resolve().parent / "db.properties"
_REQUIRED_KEYS = ("driver", "server", "database")


class PropertyUtil:
    """Loads database settings from a properties file."""

    @staticmethod
    def get_property_string(file_path=None):
        path = Path(file_path) if file_path else _DEFAULT_FILE

        if not path.is_file():
            raise DatabaseConnectionException(
                f"Database properties file not found: {path}. "
                "Copy util/db.properties.example to util/db.properties and edit it."
            )

        parser = configparser.ConfigParser(interpolation=None)
        try:
            with path.open("r", encoding="utf-8") as handle:
                parser.read_file(handle)
        except (OSError, configparser.Error) as error:
            raise DatabaseConnectionException(
                f"Could not read database properties file '{path}': {error}"
            ) from error

        if not parser.has_section("db"):
            raise DatabaseConnectionException(
                f"Properties file '{path}' is missing the [db] section."
            )

        section = parser["db"]
        missing = [key for key in _REQUIRED_KEYS if not section.get(key, "").strip()]
        if missing:
            raise DatabaseConnectionException(
                f"Properties file '{path}' is missing required key(s): {', '.join(missing)}."
            )

        parts = [
            f"DRIVER={{{section['driver'].strip()}}}",
            f"SERVER={section['server'].strip()}",
            f"DATABASE={section['database'].strip()}",
        ]

        trusted = section.get("trusted_connection", "no").strip().lower()
        if trusted in ("yes", "true", "1"):
            parts.append("Trusted_Connection=yes")
        else:
            user = section.get("user", "").strip()
            password = section.get("password", "")
            if not user or not password:
                raise DatabaseConnectionException(
                    "user and password are required when trusted_connection is not 'yes'."
                )
            parts.append(f"UID={user}")
            parts.append(f"PWD={password}")

        if section.get("trust_server_certificate", "yes").strip().lower() in ("yes", "true", "1"):
            parts.append("TrustServerCertificate=yes")

        return ";".join(parts) + ";"
