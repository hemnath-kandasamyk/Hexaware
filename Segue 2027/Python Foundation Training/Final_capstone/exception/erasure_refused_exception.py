"""BR4: erasure is refused while a legal retention period applies."""

from exception.privacy_exception import PrivacyException


class ErasureRefusedException(PrivacyException):
    """Carries the human-readable reason why erasure cannot be performed."""

    def __init__(
        self,
        reason: str = "Erasure is refused because a legal retention period applies.",
        category_name: str = "",
        legal_basis: str = "",
    ) -> None:
        super().__init__(reason)
        self._reason = reason
        self._category_name = category_name
        self._legal_basis = legal_basis

    @property
    def reason(self) -> str:
        return self._reason

    @property
    def category_name(self) -> str:
        return self._category_name

    @property
    def legal_basis(self) -> str:
        return self._legal_basis
