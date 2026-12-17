"""Data principal (the individual whose personal data is processed)."""

from datetime import date


class DataPrincipal:
    """Represents one row of the ``data_principal`` table."""

    def __init__(
        self,
        principal_id: int = 0,
        full_name: str = "",
        email: str = "",
        phone: str = "",
        registered_on: date | None = None,
    ) -> None:
        self._principal_id = principal_id
        self._full_name = full_name
        self._email = email
        self._phone = phone
        self._registered_on = registered_on

    @property
    def principal_id(self) -> int:
        return self._principal_id

    @principal_id.setter
    def principal_id(self, value: int) -> None:
        self._principal_id = value

    @property
    def full_name(self) -> str:
        return self._full_name

    @full_name.setter
    def full_name(self, value: str) -> None:
        self._full_name = value

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, value: str) -> None:
        self._email = value

    @property
    def phone(self) -> str:
        return self._phone

    @phone.setter
    def phone(self, value: str) -> None:
        self._phone = value

    @property
    def registered_on(self) -> date | None:
        return self._registered_on

    @registered_on.setter
    def registered_on(self, value: date | None) -> None:
        self._registered_on = value

    def __str__(self) -> str:
        return (
            f"DataPrincipal(id={self._principal_id}, name='{self._full_name}', "
            f"email='{self._email}', registered_on={self._registered_on})"
        )

    def __repr__(self) -> str:
        return self.__str__()
