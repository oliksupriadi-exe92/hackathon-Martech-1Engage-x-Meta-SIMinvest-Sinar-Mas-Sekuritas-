"""Fraud scoring dan risk classification untuk FraudShield."""

from datetime import datetime, timezone
from app.schemas.fraudshield import (
    FraudClassification,
    FraudNextAction,
    FraudRisk,
    FraudShieldAssessment,
    FraudSignal,
    FraudTriggerCode,
)
from app.fraudshield.rules import FraudShieldRules, fraudshield_rules


class FraudShieldScorer:
    """Scoring dan assessment FraudShield."""

    def __init__(self, rules: FraudShieldRules | None = None) -> None:
        self.rules = rules or fraudshield_rules

    def assess(self, request) -> FraudShieldAssessment:
        """
        Evaluasi lengkap FraudShield.

        Args:
            request: FraudShieldRequest dengan data untuk evaluasi

        Returns:
            FraudShieldAssessment dengan classification, risk, signals, dll
        """
        # Evaluasi rules
        signals, trigger_code = self.rules.evaluate(request)

        # Gunakan reason_code dari request jika ada untuk mendeteksi simple mismatch
        reason_code = getattr(request, "reason_code", None)

        # Klasifikasikan fraud_risk
        fraud_risk = self.rules.classify_fraud_risk(signals, reason_code)

        # Tentukan classification dan next_action
        classification, next_action = self.rules.determine_classification_and_action(
            signals, fraud_risk, reason_code
        )

        return FraudShieldAssessment(
            applicant_id=request.applicant_id,
            recovery_case_id=request.recovery_case_id,
            kyc_submission_id=request.kyc_submission_id,
            classification=classification,
            fraud_risk=fraud_risk,
            fraud_trigger_code=trigger_code,
            signals=signals,
            next_action=next_action,
            rule_version=self.rules.rule_version,
            checked_at=datetime.now(timezone.utc),
            is_simulation=self.rules.is_simulation,
        )


def assess_fraudshield(request) -> FraudShieldAssessment:
    """
    Entry point utama untuk evaluasi FraudShield.

    Pseudocode dari DETECTION.md:
    fraud = assess_fraudshield(input):
        signals = run_rules(input)
        risk = classify_risk(signals)
        classification, action = decide(signals, risk, reason_code)
        return Assessment(classification, risk, trigger_code, signals, action)
    """
    scorer = FraudShieldScorer()
    return scorer.assess(request)