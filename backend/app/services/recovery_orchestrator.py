"""Recovery Orchestrator - menggabungkan KYC Classifier + FraudShield untuk keputusan recovery."""

from datetime import datetime
from uuid import uuid4

from app.schemas.recovery import (
    Decision,
    Priority,
    RecoveryDecision,
    RecoveryScoreComponents,
    RecoveryState,
    Thresholds,
    Weights,
    BASE_RECOVERABILITY,
)
from app.schemas.kyc import KYCClassification, ReasonCode, NextAction as KYCNextAction
from app.fraudshield.engine import FraudShieldAssessment, assess_fraudshield_with_fallback


class RecoveryOrchestrator:
    """
    Orchestrator untuk menentukan Recovery Decision.

    Alur (DETECTION.md 5.3 Matriks Keputusan):
    - Fraud Risk low + Recovery Score >= 70 → AUTOMATIC_RECOVERY
    - Fraud Risk low + Recovery Score < 70 → LIMITED_RECOVERY / STAFF_REVIEW
    - Fraud Risk medium + Recovery Score >= 70 → STAFF_REVIEW (terarah)
    - Fraud Risk medium + Recovery Score < 70 → STAFF_REVIEW
    - Fraud Risk high + any score → HOLD_AND_ESCALATE

    Jika fraud.next_action == "needs_human_review" → HOLD_AND_ESCALATE
    """

    def __init__(self) -> None:
        self.thresholds = Thresholds()

    def calculate_score(
        self,
        kyc: KYCClassification,
        fraud: FraudShieldAssessment,
    ) -> RecoveryScoreComponents:
        """Hitung komponen recovery score (skala 0-100)."""
        # Base recoverability dari reason_code
        base = BASE_RECOVERABILITY.get(kyc.reason_code.value, 50)

        # Confidence sebagai user_engagement_signal (0-100)
        user_engagement = int(kyc.confidence * 100)

        # Data completeness - untuk MVP gunakan default
        data_completeness = 80

        # Model probability - untuk MVP gunakan default
        model_probability = 80

        return RecoveryScoreComponents(
            base_reason_recoverability=base,
            user_engagement_signal=user_engagement,
            data_completeness_signal=data_completeness,
            model_recovery_probability=model_probability,
        )

    def _compute_total_score(self, components: RecoveryScoreComponents) -> int:
        """Hitung total recovery score (0-100)."""
        total = (
            Weights.BASE_REASON * components.base_reason_recoverability
            + Weights.USER_ENGAGEMENT * components.user_engagement_signal
            + Weights.DATA_COMPLETENESS * components.data_completeness_signal
            + Weights.MODEL_PROBABILITY * components.model_recovery_probability
        )
        return int(round(total))

    def decide(
        self,
        kyc: KYCClassification,
        fraud: FraudShieldAssessment,
        score_components: RecoveryScoreComponents,
        total_score: int,
    ) -> RecoveryDecision:
        """Tentukan keputusan berdasarkan score dan fraud_risk (DETECTION.md 5.3)."""
        fraud_risk = fraud.fraud_risk.value if hasattr(fraud.fraud_risk, 'value') else str(fraud.fraud_risk)

        # Jika fraud next_action needs_human_review → HOLD_AND_ESCALATE
        fraud_next_action = fraud.next_action.value if hasattr(fraud.next_action, 'value') else str(fraud.next_action)
        if fraud_next_action == "needs_human_review":
            return RecoveryDecision(
                reason_code=kyc.reason_code.value,
                fraud_risk=fraud_risk,
                recovery_score=total_score,
                decision=Decision.HOLD_AND_ESCALATE,
                next_action="needs_human_review",
                score_components=score_components,
                is_simulation=True,
            )

        # Matriks Keputusan DETECTION.md 5.3
        if fraud_risk == "low" and total_score >= self.thresholds.RECOVERY_SCORE_HIGH:
            decision = Decision.AUTOMATIC_RECOVERY
            next_action = "automatic_recovery"
        elif fraud_risk == "low" and total_score < self.thresholds.RECOVERY_SCORE_HIGH:
            decision = Decision.LIMITED_RECOVERY
            next_action = "guided_resubmission"
        elif fraud_risk == "medium" and total_score >= self.thresholds.RECOVERY_SCORE_HIGH:
            decision = Decision.STAFF_REVIEW
            next_action = "needs_human_review"
        elif fraud_risk == "medium" and total_score < self.thresholds.RECOVERY_SCORE_HIGH:
            decision = Decision.STAFF_REVIEW
            next_action = "needs_human_review"
        elif fraud_risk == "high":
            decision = Decision.HOLD_AND_ESCALATE
            next_action = "needs_human_review"
        else:
            decision = Decision.HOLD_AND_ESCALATE
            next_action = "needs_human_review"

        return RecoveryDecision(
            reason_code=kyc.reason_code.value,
            fraud_risk=fraud_risk,
            recovery_score=total_score,
            decision=decision,
            next_action=next_action,
            score_components=score_components,
            is_simulation=True,
        )

    def orchestrate(
        self,
        kyc: KYCClassification,
        fraud: FraudShieldAssessment | None = None,
    ) -> RecoveryDecision:
        """
        Entry point utama: KYC + FraudShield → RecoveryDecision.

        Jika fraud tidak disediakan, gunakan fallback (LOW risk, no signals).
        """
        if fraud is None:
            fraud = FraudShieldAssessment(
                applicant_id=kyc.applicant_id,
                classification="correctable_data_issue",
                fraud_risk="low",
                fraud_trigger_code=None,
                signals=[],
                next_action="automatic_recovery",
                rule_version="default",
                checked_at=datetime.utcnow(),
                is_simulation=True,
            )

        components = self.calculate_score(kyc, fraud)
        total_score = self._compute_total_score(components)
        return self.decide(kyc, fraud, components, total_score)


recovery_orchestrator = RecoveryOrchestrator()