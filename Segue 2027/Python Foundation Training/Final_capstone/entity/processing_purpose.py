"""Processing purpose (why personal data is used)."""


class ProcessingPurpose:
    """Represents one row of the ``processing_purpose`` table."""

    def __init__(
        self,
        purpose_id: int = 0,
        purpose_name: str = "",
        description: str = "",
    ) -> None:
        self._purpose_id = purpose_id
        self._purpose_name = purpose_name
        self._description = description

    @property
    def purpose_id(self) -> int:
        return self._purpose_id

    @purpose_id.setter
    def purpose_id(self, value: int) -> None:
        self._purpose_id = value

    @property
    def purpose_name(self) -> str:
        return self._purpose_name

    @purpose_name.setter
    def purpose_name(self, value: str) -> None:
        self._purpose_name = value

    @property
    def description(self) -> str:
        return self._description

    @description.setter
    def description(self, value: str) -> None:
        self._description = value

    def __str__(self) -> str:
        return (
            f"ProcessingPurpose(id={self._purpose_id}, "
            f"name='{self._purpose_name}', description='{self._description}')"
        )

    def __repr__(self) -> str:
        return self.__str__()
