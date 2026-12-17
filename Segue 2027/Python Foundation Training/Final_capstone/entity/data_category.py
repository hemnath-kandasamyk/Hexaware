"""Data category (the kind of personal data held)."""


class DataCategory:
    """Represents one row of the ``data_category`` table."""

    SENSITIVITY_LEVELS = ("Low", "Medium", "High")

    def __init__(
        self,
        category_id: int = 0,
        category_name: str = "",
        sensitivity: str = "Medium",
    ) -> None:
        self._category_id = category_id
        self._category_name = category_name
        self._sensitivity = sensitivity

    @property
    def category_id(self) -> int:
        return self._category_id

    @category_id.setter
    def category_id(self, value: int) -> None:
        self._category_id = value

    @property
    def category_name(self) -> str:
        return self._category_name

    @category_name.setter
    def category_name(self, value: str) -> None:
        self._category_name = value

    @property
    def sensitivity(self) -> str:
        return self._sensitivity

    @sensitivity.setter
    def sensitivity(self, value: str) -> None:
        self._sensitivity = value

    def __str__(self) -> str:
        return (
            f"DataCategory(id={self._category_id}, "
            f"name='{self._category_name}', sensitivity='{self._sensitivity}')"
        )

    def __repr__(self) -> str:
        return self.__str__()
