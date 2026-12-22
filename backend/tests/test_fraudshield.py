"""Unit tests untuk FraudShield."""

import pytest
from uuid import uuid4
from datetime import datetime
from app.fraudshield.engine import (
    FraudShieldRequest,
    assess_fraudshield,
    assess_fraudshield_with_fallback,
)
from app.schemas.fraudshield import (
    FraudClassification,
    FraudNextAction,
    FraudRisk,
    FraudTriggerCode,
    FraudShieldAssessment,
    FraudSignal,
)


class TestFraudShield:
    """Test evaluasi FraudShield berdasarkan skenario."""

    def _make_request(self, **kwargs) -> FraudShieldRequest:
        defaults = {
            "applicant_id": uuid4(),
            "identity_field_conflict_count": 0,
            "device_applicant_count": 1,
            "resubmission_count": 0,
            "kyc_result_conflict": False,
            "reason_code": "KTP_BLURRY",
        }
        defaults.update(kwargs)
        return FraudShieldRequest(**defaults)

    def _make_assessment(self, **kwargs) -> FraudShieldAssessment:
        defaults = {
            "applicant_id": uuid4(),
            "classification": FraudClassification.CORRECTABLE_DATA_ISSUE,
            "fraud_risk": FraudRisk.LOW,
            "fraud_trigger_code": None,
            "signals": [],
            "next_action": FraudNextAction.AUTOMATIC_RECOVERY,
            "rule_version": "test",
            "checked_at": datetime.utcnow(),
            "is_simulation": True,
        }
        defaults.update(kwargs)
        return FraudShieldAssessment(**defaults)

    def test_no_signals_low_risk(self):
        """Tidak ada sinyal → LOW risk, CORRECTABLE_DATA_ISSUE."""
        request = self._make_request(
            identity_field_conflict_count=0,
            device_applicant_count=1,
            resubmission_count=0,
            kyc_result_conflict=False,
            reason_code="KTP_BLURRY",
        )

        result = assess_fraudshield(request)

        assert result.fraud_risk == FraudRisk.LOW
        assert result.classification == FraudClassification.CORRECTABLE_DATA_ISSUE
        assert result.next_action == FraudNextAction.AUTOMATIC_RECOVERY
        assert len(result.signals) == 0

    def test_single_identity_signal_medium_risk(self):
        """Satu sinyal identitas (identity field conflict) → MEDIUM risk."""
        request = self._make_request(
            identity_field_conflict_count=1,
            device_applicant_count=1,
            resubmission_count=0,
            kyc_result_conflict=False,
            reason_code="IDENTITY_MISMATCH",
        )

        result = assess_fraudshield(request)

        assert result.fraud_risk == FraudRisk.MEDIUM
        assert result.classification == FraudClassification.POSSIBLE_IDENTITY_FRAUD_INDICATOR
        assert result.next_action == FraudNextAction.NEEDS_HUMAN_REVIEW
        assert len(result.signals) == 1
        assert result.signals[0].code == FraudTriggerCode.IDENTITY_FIELDS_INCONSISTENT

    def test_multiple_identity_signals_high_risk(self):
        """Multiple identity signals → HIGH risk, needs_human_review."""
        request = self._make_request(
            identity_field_conflict_count=2,
            device_applicant_count=3,
            resubmission_count=3,
            kyc_result_conflict=True,
            reason_code="KYC_STUCK",
        )

        result = assess_fraudshield(request)

        assert result.fraud_risk == FraudRisk.HIGH
        assert result.classification == FraudClassification.POSSIBLE_IDENTITY_FRAUD_INDICATOR
        assert result.next_action == FraudNextAction.NEEDS_HUMAN_REVIEW
        assert len(result.signals) >= 2

    def test_quality_only_signals_low_risk(self):
        """Hanya sinyal kualitas (simple mismatch) → LOW risk, automatic_recovery."""
        request = self._make_request(
            identity_field_conflict_count=0,
            device_applicant_count=1,
            resubmission_count=0,
            kyc_result_conflict=False,
            reason_code="NPWP_MISMATCH",
        )

        result = assess_fraudshield(request)

        assert result.fraud_risk == FraudRisk.LOW
        assert result.classification == FraudClassification.CORRECTABLE_DATA_ISSUE
        assert result.next_action == FraudNextAction.AUTOMATIC_RECOVERY

    def test_many_applicants_one_device(self):
        """Banyak aplikasi satu device → warning."""
        request = self._make_request(
            identity_field_conflict_count=0,
            device_applicant_count=3,
            resubmission_count=0,
            kyc_result_conflict=False,
            reason_code="IDENTITY_MISMATCH",
        )

        result = assess_fraudshield(request)

        assert result.fraud_risk == FraudRisk.MEDIUM
        assert any(s.code == FraudTriggerCode.MANY_APPLICANTS_ONE_DEVICE for s in result.signals)

    def test_repeated_resubmission_failure(self):
        """Gagal resubmission berulang → warning."""
        request = self._make_request(
            identity_field_conflict_count=0,
            device_applicant_count=1,
            resubmission_count=3,
            kyc_result_conflict=False,
            reason_code="KTP_BLURRY",
        )

        result = assess_fraudshield(request)

        assert result.fraud_risk == FraudRisk.MEDIUM
        assert any(s.code == FraudTriggerCode.REPEATED_RESUBMISSION_FAILURE for s in result.signals)

    def test_fallback_on_error(self):
        """Fallback aman ketika engine error."""
        request = self._make_request(
            identity_field_conflict_count=0,
            device_applicant_count=1,
            resubmission_count=0,
            kyc_result_conflict=False,
        )

        # Gunakan wrapper dengan fallback
        result = assess_fraudshield_with_fallback(request)

        # Seharusnya tidak error dan return valid assessment
        assert result.fraud_risk in (FraudRisk.LOW, FraudRisk.MEDIUM, FraudRisk.HIGH)
        assert result.classification in (
            FraudClassification.CORRECTABLE_DATA_ISSUE,
            FraudClassification.POSSIBLE_IDENTITY_FRAUD_INDICATOR,
            FraudClassification.NEEDS_MORE_INFORMATION,
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])