"""FraudShield package - rule-based fraud detection engine (simulasi)."""

from app.fraudshield.engine import (
    FraudShieldRequest,
    FraudShieldAssessment,
    FraudSignal,
    FraudTriggerCode,
    FraudClassification,
    FraudRisk,
    FraudNextAction,
    assess_fraudshield,
    assess_fraudshield_with_fallback,
    FraudShieldRules,
    FraudShieldScorer,
    fraudshield_rules,
)

__all__ = [
    "FraudShieldRequest",
    "FraudShieldAssessment",
    "FraudSignal",
    "FraudTriggerCode",
    "FraudClassification",
    "FraudRisk",
    "FraudNextAction",
    "assess_fraudshield",
    "assess_fraudshield_with_fallback",
    "FraudShieldRules",
    "FraudShieldScorer",
    "fraudshield_rules",
]

# Version
__version__ = "demo-rules-1"