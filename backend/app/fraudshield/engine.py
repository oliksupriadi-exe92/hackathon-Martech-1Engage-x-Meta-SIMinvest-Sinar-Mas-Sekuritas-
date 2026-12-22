"""Main entry point FraudShield - public API."""

from app.fraudshield.fallback import assess_fraudshield_with_fallback
from app.fraudshield.rules import FraudShieldRules, fraudshield_rules
from app.fraudshield.scoring import FraudShieldScorer, assess_fraudshield
from app.schemas.fraudshield import (
    FraudClassification,
    FraudNextAction,
    FraudRisk,
    FraudShieldAssessment,
    FraudShieldRequest,
    FraudSignal,
    FraudTriggerCode,
)

# Re-export untuk konsumsi mudah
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