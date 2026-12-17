"""User-defined exceptions for the privacy consent system."""

from exception.consent_not_valid_exception import ConsentNotValidException
from exception.consent_withdrawn_exception import ConsentWithdrawnException
from exception.duplicate_record_exception import DuplicateRecordException
from exception.erasure_refused_exception import ErasureRefusedException
from exception.invalid_data_exception import InvalidDataException
from exception.privacy_exception import PrivacyException
from exception.record_not_found_exception import RecordNotFoundException
from exception.request_overdue_exception import RequestOverdueException

__all__ = [
    "PrivacyException",
    "ConsentNotValidException",
    "ConsentWithdrawnException",
    "RequestOverdueException",
    "ErasureRefusedException",
    "RecordNotFoundException",
    "DuplicateRecordException",
    "InvalidDataException",
]
