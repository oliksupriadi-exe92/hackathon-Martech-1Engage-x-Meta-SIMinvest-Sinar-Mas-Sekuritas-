"""Skema Pydantic untuk modul FraudShield."""

from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class FraudClassification(str, Enum):
    """Klasifikasi output FraudShield."""
    CORRECTABLE_DATA_ISSUE = "correctable_data_issue"
    POSSIBLE_IDENTITY_FRAUD_INDICATOR = "possible_identity_fraud_indicator"
    NEEDS_MORE_INFORMATION = "needs_more_information"


class FraudTriggerCode(str, Enum):
    """Kode sinyal FraudShield (kanonik dari DETECTION.md & API_DATABASE.md)."""
    IDENTITY_FIELDS_INCONSISTENT = "IDENTITY_FIELDS_INCONSISTENT"
    MANY_APPLICANTS_ONE_DEVICE = "MANY_APPLICANTS_ONE_DEVICE"
    REPEATED_RESUBMISSION_FAILURE = "REPEATED_RESUBMISSION_FAILURE"
    DOCUMENT_FIELDS_CHANGE_REPEATEDLY = "DOCUMENT_FIELDS_CHANGE_REPEATEDLY"
    KYC_RESULT_CONFLICT = "KYC_RESULT_CONFLICT"
    UNUSUAL_RECOVERY_PATTERN = "UNUSUAL_RECOVERY_PATTERN"


class FraudRisk(str, Enum):
    """Tingkat risiko fraud (simulasi)."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class FraudNextAction(str, Enum):
    """Next action dari FraudShield."""
    AUTOMATIC_RECOVERY = "automatic_recovery"
    NEEDS_HUMAN_REVIEW = "needs_human_review"
    REQUEST_HUMAN = "request_human"


class FraudSignal(BaseModel):
    """Sinyal individual FraudShield."""
    model_config = ConfigDict(extra="forbid")

    code: FraudTriggerCode
    description: str
    source: str
    severity: str = "info"  # info, warning, critical


class FraudShieldAssessment(BaseModel):
    """Hasil assessment FraudShield lengkap."""
    model_config = ConfigDict(extra="forbid")

    applicant_id: UUID
    recovery_case_id: UUID | None = None
    kyc_submission_id: UUID | None = None
    classification: FraudClassification
    fraud_trigger_code: FraudTriggerCode | None = None
    fraud_risk: FraudRisk
    signals: list[FraudSignal] = Field(default_factory=list)
    next_action: FraudNextAction
    rule_version: str = "demo-rules-1"
    model_name: str | None = None
    model_version: str | None = None
    feature_version: str | None = None
    checked_at: datetime
    is_simulation: bool = True


class FraudShieldRequest(BaseModel):
    """Input untuk assessment FraudShield."""
    model_config = ConfigDict(extra="forbid")

    applicant_id: UUID
    recovery_case_id: UUID | None = None
    kyc_submission_id: UUID | None = None
    reason_code: str | None = None
    document_quality: str | None = None
    identity_consistency: str | None = None
    resubmission_count: int = 0
    device_applicant_count: int = 1
    identity_field_conflict_count: int = 0
    kyc_result_conflict: bool = False
    is_simulation: bool = True