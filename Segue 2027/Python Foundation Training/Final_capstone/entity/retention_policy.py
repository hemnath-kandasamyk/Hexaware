"""Retention policy governing how long a data category may be held."""


class RetentionPolicy:
    """Represents one row of the ``retention_policy`` table."""

    def __init__(
        self,
        policy_id: int = 0,
        category_id: int = 0,
        retention_days: int = 0,
        legal_hold: bool = False,
        legal_basis: str = "",
    ) -> None:
        self._policy_id = policy_id
        self._category_id = category_id
        self._retention_days = retention_days
        self._legal_hold = legal_hold
        self._legal_basis = legal_basis

    @property
    def policy_id(self) -> int:
        return self._policy_id

    @policy_id.setter
    def policy_id(self, value: int) -> None:
        self._policy_id = value

    @property
    def category_id(self) -> int:
        return self._category_id

    @category_id.setter
    def category_id(self, value: int) -> None:
        self._category_id = value

    @property
    def retention_days(self) -> int:
        return self._retention_days

    @retention_days.setter
    def retention_days(self, value: int) -> None:
        self._retention_days = value

    @property
    def legal_hold(self) -> bool:
        return self._legal_hold

    @legal_hold.setter
    def legal_hold(self, value: bool) -> None:
        self._legal_hold = value

    @property
    def legal_basis(self) -> str:
        return self._legal_basis

    @legal_basis.setter
    def legal_basis(self, value: str) -> None:
        self._legal_basis = value

    def __str__(self) -> str:
        return (
            f"RetentionPolicy(id={self._policy_id}, category_id={self._category_id}, "
            f"retention_days={self._retention_days}, legal_hold={self._legal_hold}, "
            f"legal_basis='{self._legal_basis}')"
        )

    def __repr__(self) -> str:
        return self.__str__()
