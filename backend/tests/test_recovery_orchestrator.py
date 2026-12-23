"""Unit tests untuk Recovery Orchestrator."""

import pytest
from uuid import uuid4
from datetime import datetime, timezone
from app.services.recovery_orchestrator import RecoveryOrchestrator, recovery_orchestrator
from app.schemas.kyc import KYCClassification, ReasonCode, NextAction as KYCNextAction
from app.schemas.fraudshield import (
    FraudClassification,
    FraudNextAction,
    FraudRisk,
    FraudShieldAssessment,
)
from app.schemas.recovery import Decision, Priority, RecoveryState


class TestRecoveryOrchestrator:
    """Test keputusan recovery dari kombinasi KYC + FraudShield."""

    def setup_method(self):
        self.orchestrator = RecoveryOrchestrator()

    def _make_kyc(self, reason_code: ReasonCode, confidence: float = 0.9) -> KYCClassification:
        return KYCClassification(
            applicant_id=uuid4(),
            reason_code=reason_code,
            reason_label="Test Label",
            source="test",
            last_known_step="test_step",
            recommended_action=KYCNextAction.GUIDED_RESUBMISSION,
            confidence=confidence,
            is_simulation=True,
        )

    def _make_fraud(
        self,
        risk: FraudRisk = FraudRisk.LOW,
        classification: FraudClassification = FraudClassification.CORRECTABLE_DATA_ISSUE,
    ) -> FraudShieldAssessment:
        return FraudShieldAssessment(
            applicant_id=uuid4(),
            classification=classification,
            fraud_risk=risk,
            fraud_trigger_code=None,
            signals=[],
            next_action=FraudNextAction.AUTOMATIC_RECOVERY,
            rule_version="test",
            checked_at=datetime.now(timezone.utc),
            is_simulation=True,
        )

    def test_ktp_blur_low_fraud_auto_approve(self):
        """
        KTP blur + LOW fraud → AUTOMATIC_RECOVERY
        Score = base(85) * 0.4 + confidence(90) * 0.25 + data(80) * 0.2 + model(80) * 0.15
        = 34 + 22.5 + 16 + 12 = 84.5 → 85 >= 70
        """
        kyc = self._make_kyc(ReasonCode.KTP_BLURRY, 0.9)
        fraud = self._make_fraud(FraudRisk.LOW)

        decision = self.orchestrator.orchestrate(kyc, fraud)

        assert decision.decision == Decision.AUTOMATIC_RECOVERY
        assert decision.next_action == "resubmit_document"
        assert decision.recovery_score >= 70

    def test_approved_no_funding_auto_approve(self):
        """
        APPROVED_NO_FUNDING + LOW fraud → AUTOMATIC_RECOVERY
        next_action = funding_guidance (bukan resubmit_document)
        """
        kyc = self._make_kyc(ReasonCode.APPROVED_NO_FUNDING, 0.95)
        fraud = self._make_fraud(FraudRisk.LOW)

        decision = self.orchestrator.orchestrate(kyc, fraud)

        assert decision.decision == Decision.AUTOMATIC_RECOVERY
        assert decision.next_action == "funding_guidance"
        assert decision.recovery_score >= 70

    def test_npwp_mismatch_low_fraud_limited_recovery(self):
        """
        NPWP mismatch + LOW fraud → LIMITED_RECOVERY (score < 70)
        Score = base(60) * 0.4 + 0 * 0.25 + 80*0.2 + 80*0.15 = 24 + 0 + 16 + 12 = 52 < 70
        """
        kyc = self._make_kyc(ReasonCode.NPWP_MISMATCH, 0.0)
        fraud = self._make_fraud(FraudRisk.LOW)

        decision = self.orchestrator.orchestrate(kyc, fraud)

        assert decision.decision == Decision.LIMITED_RECOVERY
        assert decision.next_action == "resubmit_document"
        assert decision.recovery_score < 70

    def test_medium_fraud_staff_review(self):
        """
        Fraud MEDIUM → STAFF_REVIEW (apapun score)
        """
        kyc = self._make_kyc(ReasonCode.KTP_BLURRY, 0.9)
        fraud = self._make_fraud(
            FraudRisk.MEDIUM,
            FraudClassification.POSSIBLE_IDENTITY_FRAUD_INDICATOR,
        )

        decision = self.orchestrator.orchestrate(kyc, fraud)

        assert decision.decision == Decision.STAFF_REVIEW
        assert decision.next_action == "needs_human_review"

    def test_high_fraud_hold_escalate(self):
        """
        Fraud HIGH → HOLD_AND_ESCALATE (apapun score)
        """
        kyc = self._make_kyc(ReasonCode.KTP_BLURRY, 0.9)
        fraud = self._make_fraud(
            FraudRisk.HIGH,
            FraudClassification.POSSIBLE_IDENTITY_FRAUD_INDICATOR,
        )

        decision = self.orchestrator.orchestrate(kyc, fraud)

        assert decision.decision == Decision.HOLD_AND_ESCALATE
        assert decision.next_action == "needs_human_review"

    def test_fraud_next_action_needs_human_review_hold_escalate(self):
        """
        Jika fraud.next_action == needs_human_review → HOLD_AND_ESCALATE
        """
        kyc = self._make_kyc(ReasonCode.KTP_BLURRY, 0.9)
        fraud = FraudShieldAssessment(
            applicant_id=uuid4(),
            classification=FraudClassification.CORRECTABLE_DATA_ISSUE,
            fraud_risk=FraudRisk.LOW,
            fraud_trigger_code=None,
            signals=[],
            next_action=FraudNextAction.NEEDS_HUMAN_REVIEW,
            rule_version="test",
            checked_at=datetime.now(timezone.utc),
            is_simulation=True,
        )

        decision = self.orchestrator.orchestrate(kyc, fraud)

        assert decision.decision == Decision.HOLD_AND_ESCALATE
        assert decision.next_action == "needs_human_review"

    def test_default_fraud_when_none(self):
        """Jika fraud=None, gunakan default LOW risk."""
        kyc = self._make_kyc(ReasonCode.KTP_BLURRY, 0.9)

        decision = self.orchestrator.orchestrate(kyc, fraud=None)

        assert decision.decision == Decision.AUTOMATIC_RECOVERY
        assert decision.next_action == "resubmit_document"
        assert decision.fraud_risk == "low"

    def test_low_score_limited_recovery(self):
        """
        Score rendah + LOW fraud → LIMITED_RECOVERY
        KYC_STUCK base=70, confidence=0.0 → 70*0.4 + 0*0.25 + 16 + 12 = 28 + 0 + 28 = 56 < 70
        """
        kyc = self._make_kyc(ReasonCode.KYC_STUCK, 0.0)
        fraud = self._make_fraud(FraudRisk.LOW)

        decision = self.orchestrator.orchestrate(kyc, fraud)

        assert decision.decision == Decision.LIMITED_RECOVERY
        assert decision.next_action == "resubmit_document"
        assert decision.recovery_score < 70

    def test_orchestrate_with_message_ktp_blurry(self):
        """Test orchestrate_with_message menghasilkan decision + agent response."""
        import uuid
        kyc = self._make_kyc(ReasonCode.KTP_BLURRY, 0.9)
        fraud = self._make_fraud(FraudRisk.LOW)

        decision, agent_resp = self.orchestrator.orchestrate_with_message(
            kyc=kyc,
            fraud=fraud,
            applicant_first_name="Bima",
            case_id=str(uuid.uuid4()),
        )

        assert decision.decision == Decision.AUTOMATIC_RECOVERY
        assert decision.next_action == "resubmit_document"
        assert agent_resp.action == "resubmit_document"
        assert "Bima" in agent_resp.message
        assert agent_resp.is_simulation is True

    def test_orchestrate_with_message_approved_no_funding(self):
        """Test orchestrate_with_message untuk APPROVED_NO_FUNDING."""
        kyc = self._make_kyc(ReasonCode.APPROVED_NO_FUNDING, 0.95)
        fraud = self._make_fraud(FraudRisk.LOW)

        decision, agent_resp = self.orchestrator.orchestrate_with_message(
            kyc=kyc,
            fraud=fraud,
            applicant_first_name="Sari",
        )

        assert decision.decision == Decision.AUTOMATIC_RECOVERY
        assert decision.next_action == "funding_guidance"
        assert agent_resp.action == "funding_guidance"
        assert "Sari" in agent_resp.message

    def test_orchestrate_with_message_high_fraud(self):
        """Test orchestrate_with_message dengan HIGH fraud → needs_human."""
        kyc = self._make_kyc(ReasonCode.KTP_BLURRY, 0.9)
        fraud = self._make_fraud(FraudRisk.HIGH)

        decision, agent_resp = self.orchestrator.orchestrate_with_message(
            kyc=kyc,
            fraud=fraud,
            applicant_first_name="Dito",
        )

        assert decision.decision == Decision.HOLD_AND_ESCALATE
        assert decision.next_action == "needs_human_review"
        assert agent_resp.needs_human is True
        assert agent_resp.action == "request_human"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])