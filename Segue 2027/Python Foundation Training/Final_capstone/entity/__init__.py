"""Entity layer: plain data holders with no business logic."""

from entity.consent_record import ConsentRecord
from entity.data_category import DataCategory
from entity.data_principal import DataPrincipal
from entity.processing_purpose import ProcessingPurpose
from entity.purpose_data_category import PurposeDataCategory
from entity.report_rows import (
    ConsentRateRow,
    RequestDeadlineSummary,
    RetentionRecordRow,
)
from entity.retention_policy import RetentionPolicy
from entity.rights_request import RightsRequest

__all__ = [
    "ConsentRecord",
    "DataCategory",
    "DataPrincipal",
    "ProcessingPurpose",
    "PurposeDataCategory",
    "ConsentRateRow",
    "RequestDeadlineSummary",
    "RetentionRecordRow",
    "RetentionPolicy",
    "RightsRequest",
]
