"""Recovery Orchestrator - menggabungkan KYC Classifier + FraudShield + AI Agent untuk keputusan recovery."""

from datetime import datetime, timezone
from uuid import uuid4

from app.schemas.recovery import (
    Decision,
    RecoveryDecision,
    RecoveryScoreComponents,
    Thresholds,
    Weights,
    BASE_RECOVERABILITY,
    RecoveryState,
)
from app.schemas.kyc import KYCClassification, ReasonCode, NextAction as KYCNextAction
from app.fraudshield.engine import FraudShieldAssessment, assess_fraudshield_with_fallback
from app.ai_agent import generate_recovery_message, AgentResponse
from app.schemas.fraudshield import FraudRisk


class RecoveryOrchestrator:
    """
    Orchestrator untuk menentukan Recovery Decision dan generate AI Agent message.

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
        base = BASE_RECOVERABILITY.get(kyc.reason_code, 50)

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

    def _map_decision_to_recovery_state(self, decision: Decision, next_action: str) -> RecoveryState:
        """Map Decision dan next_action ke RecoveryState."""
        if decision == Decision.AUTOMATIC_RECOVERY:
            if next_action == "funding_guidance":
                return RecoveryState.FUNDING_GUIDANCE
            elif next_action == "first_transaction_guidance":
                return RecoveryState.FIRST_TRANSACTION_PENDING
            return RecoveryState.GUIDED_RESUBMISSION
        elif decision == Decision.LIMITED_RECOVERY:
            return RecoveryState.AWAITING_RESUBMISSION
        elif decision in (Decision.STAFF_REVIEW, Decision.HOLD_AND_ESCALATE):
            return RecoveryState.HUMAN_REVIEW
        elif decision == Decision.NO_CONTACT:
            return RecoveryState.OPTED_OUT
        return RecoveryState.DETECTED

    def _get_last_known_step(self, kyc: KYCClassification) -> str | None:
        """Dapatkan last_known_step dari KYC classification."""
        return kyc.last_known_step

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
        # next_action harus cocok dengan DB constraint: resubmit_document, funding_guidance,
        # first_transaction_guidance, needs_human_review, request_human, opt_out, validate_resubmission
        if fraud_risk == "low" and total_score >= self.thresholds.RECOVERY_SCORE_HIGH:
            decision = Decision.AUTOMATIC_RECOVERY
            # Tentukan next_action berdasarkan reason_code
            if kyc.reason_code == ReasonCode.APPROVED_NO_FUNDING:
                next_action = "funding_guidance"
            elif kyc.reason_code == ReasonCode.FUNDED_NO_FIRST_TRANSACTION:
                next_action = "first_transaction_guidance"
            else:
                next_action = "resubmit_document"
        elif fraud_risk == "low" and total_score < self.thresholds.RECOVERY_SCORE_HIGH:
            decision = Decision.LIMITED_RECOVERY
            next_action = "resubmit_document"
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
                checked_at=datetime.now(timezone.utc),
                is_simulation=True,
            )

        components = self.calculate_score(kyc, fraud)
        total_score = self._compute_total_score(components)
        return self.decide(kyc, fraud, components, total_score)

    def orchestrate_with_message(
        self,
        kyc: KYCClassification,
        fraud: FraudShieldAssessment | None = None,
        applicant_first_name: str = "Pengguna",
        case_id: str | None = None,
        conversation_history: list[dict] | None = None,
    ) -> tuple[RecoveryDecision, AgentResponse]:
        """
        Entry point lengkap: KYC + FraudShield → RecoveryDecision + AI Agent Message.

        Returns:
            Tuple of (RecoveryDecision, AgentResponse)
        """
        decision = self.orchestrate(kyc, fraud)

        # Map decision ke RecoveryState untuk AI Agent context
        recovery_state = self._map_decision_to_recovery_state(decision.decision, decision.next_action)
        fraud_risk = FraudRisk(decision.fraud_risk) if isinstance(decision.fraud_risk, str) else decision.fraud_risk
        last_known_step = self._get_last_known_step(kyc)

        # Generate AI Agent message
        agent_response = generate_recovery_message(
            applicant_first_name=applicant_first_name,
            reason_code=kyc.reason_code,
            recovery_state=recovery_state,
            fraud_risk=fraud_risk,
            case_id=case_id,
            last_known_step=last_known_step,
            conversation_history=conversation_history,
        )

        return decision, agent_response


recovery_orchestrator = RecoveryOrchestrator()