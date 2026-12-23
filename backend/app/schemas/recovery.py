"""Skema Pydantic untuk Recovery Case dan scoring."""

from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RecoveryState(str, Enum):
    """State recovery case (kanonik dari ARCHITECTURE.md)."""
    DETECTED = "detected"
    AGENT_CONTACTED = "agent_contacted"
    GUIDED_RESUBMISSION = "guided_resubmission"
    AWAITING_RESUBMISSION = "awaiting_resubmission"
    REVALIDATION_PENDING = "revalidation_pending"
    FUNDING_GUIDANCE = "funding_guidance"
    FIRST_TRANSACTION_PENDING = "first_transaction_pending"
    HUMAN_REVIEW = "human_review"
    RESOLVED = "resolved"
    OPTED_OUT = "opted_out"


class Priority(str, Enum):
    """Prioritas simulasi untuk Recovery Queue."""
    P0 = "P0"
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"


class Decision(str, Enum):
    """Keputusan routing prototype."""
    AUTOMATIC_RECOVERY = "automatic_recovery"
    LIMITED_RECOVERY = "limited_recovery"
    STAFF_REVIEW = "staff_review"
    HOLD_AND_ESCALATE = "hold_and_escalate"
    NO_CONTACT = "no_contact"


class RecoveryScoreComponents(BaseModel):
    """Komponen Recovery Score untuk transparansi."""
    model_config = ConfigDict(extra="forbid")

    base_reason_recoverability: int = Field(ge=0, le=100)
    user_engagement_signal: int = Field(ge=0, le=100)
    data_completeness_signal: int = Field(ge=0, le=100)
    model_recovery_probability: int = Field(ge=0, le=100)


class RecoveryDecision(BaseModel):
    """Hasil keputusan routing recovery."""
    model_config = ConfigDict(extra="forbid")

    reason_code: str
    fraud_risk: str  # FraudRisk enum sebagai string
    recovery_score: int = Field(ge=0, le=100)
    decision: Decision
    next_action: str
    score_components: RecoveryScoreComponents | None = None
    is_simulation: bool = True


# Konstanta ambang (simulasi) - mudah diubah
class Thresholds:
    """Ambang keputusan simulasi (label simulasi)."""

    # Recovery Score threshold
    RECOVERY_SCORE_HIGH = 70  # Cocok untuk automatic recovery
    RECOVERY_SCORE_LOW = 40   # Di bawah ini jangan dorong recovery otomatis

    # Fraud Risk mapping
    FRAUD_RISK_LOW = "low"
    FRAUD_RISK_MEDIUM = "medium"
    FRAUD_RISK_HIGH = "high"

    # Priority mapping
    PRIORITY_P0 = "P0"
    PRIORITY_P1 = "P1"
    PRIORITY_P2 = "P2"
    PRIORITY_P3 = "P3"


# Bobot Recovery Score (simulasi)
class Weights:
    """Bobot Recovery Score (simulasi/asumsi)."""

    BASE_REASON = 0.40
    USER_ENGAGEMENT = 0.25
    DATA_COMPLETENESS = 0.20
    MODEL_PROBABILITY = 0.15


# Base recoverability per reason_code (simulasi)
# Gunakan ReasonCode enum sebagai key untuk type safety
from app.schemas.kyc import ReasonCode

BASE_RECOVERABILITY: dict[ReasonCode, int] = {
    ReasonCode.KTP_BLURRY: 85,
    ReasonCode.SELFIE_BLURRY: 80,
    ReasonCode.NPWP_MISMATCH: 60,
    ReasonCode.BANK_INFO_MISMATCH: 55,
    ReasonCode.KYC_STUCK: 70,
    ReasonCode.APPROVED_NO_FUNDING: 75,
    ReasonCode.FUNDED_NO_FIRST_TRANSACTION: 65,
}