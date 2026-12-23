"""Fallback aman untuk FraudShield ketika engine gagal."""

from datetime import datetime, timezone
from app.schemas.fraudshield import (
    FraudClassification,
    FraudNextAction,
    FraudRisk,
    FraudShieldAssessment,
    FraudSignal,
    FraudTriggerCode,
)
from app.fraudshield.scoring import assess_fraudshield


class FraudShieldFallbackError(Exception):
    """Exception untuk trigger fallback."""
    pass


def safe_assess_fraudshield(request, error: Exception | None = None) -> FraudShieldAssessment:
    """
    Fallback aman ketika engine gagal.

    Per DETECTION.md: "Jika engine gagal → classification=needs_more_information, next_action=needs_human_review"
    """
    return FraudShieldAssessment(
        applicant_id=request.applicant_id,
        recovery_case_id=request.recovery_case_id,
        kyc_submission_id=request.kyc_submission_id,
        classification=FraudClassification.NEEDS_MORE_INFORMATION,
        fraud_risk=FraudRisk.LOW,
        fraud_trigger_code=None,
        signals=[],
        next_action=FraudNextAction.NEEDS_HUMAN_REVIEW,
        rule_version="fallback",
        checked_at=datetime.now(timezone.utc),
        is_simulation=True,
    )


def assess_fraudshield_with_fallback(request) -> FraudShieldAssessment:
    """
    Wrapper dengan fallback otomatis.

    Coba evaluasi normal, jika gagal gunakan fallback aman.
    """
    try:
        return assess_fraudshield(request)
    except Exception as e:
        # Log error di production, untuk MVP return fallback
        return safe_assess_fraudshield(request, e)