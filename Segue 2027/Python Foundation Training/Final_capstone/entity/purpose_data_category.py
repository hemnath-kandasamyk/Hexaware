"""Junction between a processing purpose and a data category."""


class PurposeDataCategory:
    """Represents one row of the ``purpose_data_category`` junction table."""

    def __init__(self, purpose_id: int = 0, category_id: int = 0) -> None:
        self._purpose_id = purpose_id
        self._category_id = category_id

    @property
    def purpose_id(self) -> int:
        return self._purpose_id

    @purpose_id.setter
    def purpose_id(self, value: int) -> None:
        self._purpose_id = value

    @property
    def category_id(self) -> int:
        return self._category_id

    @category_id.setter
    def category_id(self, value: int) -> None:
        self._category_id = value

    def __str__(self) -> str:
        return f"PurposeDataCategory(purpose_id={self._purpose_id}, category_id={self._category_id})"

    def __repr__(self) -> str:
        return self.__str__()
