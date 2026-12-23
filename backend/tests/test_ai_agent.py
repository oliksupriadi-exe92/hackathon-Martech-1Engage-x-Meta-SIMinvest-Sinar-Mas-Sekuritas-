"""Test untuk AI Agent."""

import pytest
from uuid import uuid4

from app.ai_agent import (
    build_agent_context,
    generate_recovery_message,
    build_fallback_response,
    get_fallback_message,
    get_fallback_action,
    SYSTEM_PROMPT,
    FALLBACK_TEMPLATES,
    AgentResponse,
)
from app.ai_agent.context import AgentContext, get_reason_label, get_recommended_action
from app.schemas.kyc import ReasonCode, NextAction
from app.schemas.recovery import RecoveryState
from app.schemas.fraudshield import FraudRisk


class TestContextBuilder:
    """Test context builder."""

    def test_build_agent_context_ktp_blurry(self):
        """Test context untuk KTP_BLURRY."""
        ctx = build_agent_context(
            applicant_first_name="Bima",
            reason_code=ReasonCode.KTP_BLURRY,
            recovery_state=RecoveryState.GUIDED_RESUBMISSION,
            fraud_risk=FraudRisk.LOW,
            case_id=uuid4(),
            last_known_step="document_upload",
        )

        assert isinstance(ctx, AgentContext)
        assert ctx.applicant_first_name == "Bima"
        assert ctx.reason_code == ReasonCode.KTP_BLURRY
        assert ctx.recovery_state == RecoveryState.GUIDED_RESUBMISSION
        assert ctx.fraud_risk_for_routing_only == FraudRisk.LOW
        assert "resubmit_document" in ctx.allowed_actions
        assert "request_human" in ctx.allowed_actions
        assert "opt_out" in ctx.allowed_actions
        assert ctx.is_simulation is True

    def test_build_agent_context_approved_no_funding(self):
        """Test context untuk APPROVED_NO_FUNDING."""
        ctx = build_agent_context(
            applicant_first_name="Sari",
            reason_code=ReasonCode.APPROVED_NO_FUNDING,
            recovery_state=RecoveryState.FUNDING_GUIDANCE,
            fraud_risk=FraudRisk.LOW,
        )

        assert ctx.reason_code == ReasonCode.APPROVED_NO_FUNDING
        assert ctx.recovery_state == RecoveryState.FUNDING_GUIDANCE
        assert "funding_guidance" in ctx.allowed_actions
        assert "request_human" in ctx.allowed_actions

    def test_build_agent_context_funded_no_first_tx(self):
        """Test context untuk FUNDED_NO_FIRST_TRANSACTION."""
        ctx = build_agent_context(
            applicant_first_name="Raka",
            reason_code=ReasonCode.FUNDED_NO_FIRST_TRANSACTION,
            recovery_state=RecoveryState.FIRST_TRANSACTION_PENDING,
            fraud_risk=FraudRisk.LOW,
        )

        assert "first_transaction_guidance" in ctx.allowed_actions

    def test_build_agent_context_human_review(self):
        """Test context untuk HUMAN_REVIEW state."""
        ctx = build_agent_context(
            applicant_first_name="Dito",
            reason_code=ReasonCode.NPWP_MISMATCH,
            recovery_state=RecoveryState.HUMAN_REVIEW,
            fraud_risk=FraudRisk.HIGH,
        )

        # Di human_review, action utamanya request_human
        assert "request_human" in ctx.allowed_actions
        assert "opt_out" in ctx.allowed_actions
        # resubmit_document tidak boleh ada di human_review
        assert "resubmit_document" not in ctx.allowed_actions

    def test_build_agent_context_resolved(self):
        """Test context untuk RESOLVED state."""
        ctx = build_agent_context(
            applicant_first_name="Maya",
            reason_code=ReasonCode.KTP_BLURRY,
            recovery_state=RecoveryState.RESOLVED,
            fraud_risk=FraudRisk.LOW,
        )

        assert ctx.allowed_actions == ["none"]

    def test_build_agent_context_opted_out(self):
        """Test context untuk OPTED_OUT state."""
        ctx = build_agent_context(
            applicant_first_name="Bima",
            reason_code=ReasonCode.KTP_BLURRY,
            recovery_state=RecoveryState.OPTED_OUT,
            fraud_risk=FraudRisk.LOW,
        )

        assert ctx.allowed_actions == ["none"]


class TestHelperFunctions:
    """Test helper functions."""

    def test_get_reason_label(self):
        """Test get_reason_label untuk semua reason_code."""
        assert get_reason_label(ReasonCode.KTP_BLURRY) == "Foto KTP kurang jelas"
        assert get_reason_label(ReasonCode.SELFIE_BLURRY) == "Foto selfie kurang jelas"
        assert get_reason_label(ReasonCode.NPWP_MISMATCH) == "Data NPWP tidak cocok"
        assert get_reason_label(ReasonCode.BANK_INFO_MISMATCH) == "Informasi bank tidak cocok"
        assert get_reason_label(ReasonCode.KYC_STUCK) == "Proses KYC macet"
        assert get_reason_label(ReasonCode.APPROVED_NO_FUNDING) == "Disetujui belum mendanai"
        assert get_reason_label(ReasonCode.FUNDED_NO_FIRST_TRANSACTION) == "Sudah mendanai belum transaksi"

    def test_get_recommended_action(self):
        """Test get_recommended_action mapping."""
        assert get_recommended_action(ReasonCode.KTP_BLURRY) == "guided_resubmission"
        assert get_recommended_action(ReasonCode.SELFIE_BLURRY) == "guided_resubmission"
        assert get_recommended_action(ReasonCode.NPWP_MISMATCH) == "needs_human_review"
        assert get_recommended_action(ReasonCode.BANK_INFO_MISMATCH) == "needs_human_review"
        assert get_recommended_action(ReasonCode.KYC_STUCK) == "guided_resubmission"
        assert get_recommended_action(ReasonCode.APPROVED_NO_FUNDING) == "funding_guidance"
        assert get_recommended_action(ReasonCode.FUNDED_NO_FIRST_TRANSACTION) == "first_transaction_guidance"


class TestFallbackTemplates:
    """Test fallback templates."""

    def test_get_fallback_message_all_reasons(self):
        """Test semua reason_code punya template."""
        for reason in ReasonCode:
            msg = get_fallback_message(reason.value)
            assert isinstance(msg, str)
            assert len(msg) > 0

    def test_get_fallback_message_unknown_reason(self):
        """Test reason tidak dikenal pakai DEFAULT."""
        msg = get_fallback_message("UNKNOWN_REASON")
        assert msg == FALLBACK_TEMPLATES["DEFAULT"]

    def test_get_fallback_action_all_reasons(self):
        """Test semua reason_code punya default action."""
        for reason in ReasonCode:
            action = get_fallback_action(reason.value)
            assert action in [
                "resubmit_document",
                "funding_guidance",
                "first_transaction_guidance",
                "request_human",
            ]

    def test_build_fallback_response_ktp_blurry(self):
        """Test build_fallback_response untuk KTP_BLURRY."""
        resp = build_fallback_response(
            reason_code="KTP_BLURRY",
            applicant_first_name="Bima",
            needs_human=False,
        )

        assert isinstance(resp, AgentResponse)
        assert "Bima" in resp.message
        assert "KTP" in resp.message
        assert resp.action == "resubmit_document"
        assert resp.needs_human is False
        assert resp.is_simulation is True

    def test_build_fallback_response_human_review(self):
        """Test build_fallback_response dengan needs_human=True."""
        resp = build_fallback_response(
            reason_code="NPWP_MISMATCH",
            applicant_first_name="Maya",
            needs_human=True,
        )

        assert resp.action == "request_human"
        assert resp.needs_human is True
        # Pesan harus pakai template HUMAN_REVIEW
        assert "meninjau" in resp.message.lower() or "staf" in resp.message.lower()


class TestAgentResponse:
    """Test AgentResponse model."""

    def test_agent_response_validation(self):
        """Test validasi AgentResponse."""
        resp = AgentResponse(
            message="Test message",
            action="resubmit_document",
            needs_human=False,
            is_simulation=True,
        )
        assert resp.action == "resubmit_document"

    def test_agent_response_invalid_action(self):
        """Test action tidak valid ditolak."""
        with pytest.raises(Exception):
            AgentResponse(
                message="Test",
                action="invalid_action",
                needs_human=False,
            )


class TestSystemPrompt:
    """Test system prompt."""

    def test_system_prompt_exists(self):
        """Test SYSTEM_PROMPT terdefinisi."""
        assert isinstance(SYSTEM_PROMPT, str)
        assert len(SYSTEM_PROMPT) > 100
        assert "SIM Recovery Agent" in SYSTEM_PROMPT
        assert "is_simulation" in SYSTEM_PROMPT
        assert "resubmit_document" in SYSTEM_PROMPT
        assert "funding_guidance" in SYSTEM_PROMPT
        assert "first_transaction_guidance" in SYSTEM_PROMPT
        assert "request_human" in SYSTEM_PROMPT
        assert "opt_out" in SYSTEM_PROMPT
        assert "JSON" in SYSTEM_PROMPT


class TestGenerateRecoveryMessage:
    """Test generate_recovery_message entry point."""

    def test_generate_ktp_blurry_low_risk(self):
        """Test generate untuk KTP_BLURRY dengan fraud risk low."""
        resp = generate_recovery_message(
            applicant_first_name="Bima",
            reason_code=ReasonCode.KTP_BLURRY,
            recovery_state=RecoveryState.GUIDED_RESUBMISSION,
            fraud_risk=FraudRisk.LOW,
        )

        assert isinstance(resp, AgentResponse)
        assert resp.action == "resubmit_document"
        assert "Bima" in resp.message
        assert resp.is_simulation is True

    def test_generate_high_fraud_risk_uses_fallback(self):
        """Test fraud risk HIGH pakai fallback dengan needs_human=True."""
        resp = generate_recovery_message(
            applicant_first_name="Dito",
            reason_code=ReasonCode.KTP_BLURRY,
            recovery_state=RecoveryState.GUIDED_RESUBMISSION,
            fraud_risk=FraudRisk.HIGH,
        )

        assert resp.needs_human is True
        assert resp.action == "request_human"

    def test_generate_human_review_state(self):
        """Test recovery state HUMAN_REVIEW pakai fallback needs_human."""
        resp = generate_recovery_message(
            applicant_first_name="Dito",
            reason_code=ReasonCode.NPWP_MISMATCH,
            recovery_state=RecoveryState.HUMAN_REVIEW,
            fraud_risk=FraudRisk.MEDIUM,
        )

        assert resp.needs_human is True
        assert resp.action == "request_human"

    def test_generate_approved_no_funding(self):
        """Test APPROVED_NO_FUNDING produce funding_guidance action."""
        resp = generate_recovery_message(
            applicant_first_name="Sari",
            reason_code=ReasonCode.APPROVED_NO_FUNDING,
            recovery_state=RecoveryState.FUNDING_GUIDANCE,
            fraud_risk=FraudRisk.LOW,
        )

        assert resp.action == "funding_guidance"
        assert "pendanaan" in resp.message.lower() or "disetujui" in resp.message.lower()

    def test_generate_funded_no_first_tx(self):
        """Test FUNDED_NO_FIRST_TRANSACTION produce first_transaction_guidance."""
        resp = generate_recovery_message(
            applicant_first_name="Raka",
            reason_code=ReasonCode.FUNDED_NO_FIRST_TRANSACTION,
            recovery_state=RecoveryState.FIRST_TRANSACTION_PENDING,
            fraud_risk=FraudRisk.LOW,
        )

        assert resp.action == "first_transaction_guidance"
        assert "transaksi" in resp.message.lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
