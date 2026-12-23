"""Test untuk AI Agent (single file implementation)."""

import pytest
from uuid import uuid4

from app.ai_agent import (
    generate_recovery_message,
    create_initial_agent_message,
    FALLBACK_TEMPLATES,
    AgentResponse,
    _get_allowed_actions,
    _get_reason_label,
)
from app.schemas.kyc import ReasonCode
from app.schemas.recovery import RecoveryState
from app.schemas.fraudshield import FraudRisk


class TestHelperFunctions:
    """Test helper functions."""

    def test_get_reason_label(self):
        """Test _get_reason_label untuk semua reason_code."""
        assert _get_reason_label(ReasonCode.KTP_BLURRY) == "Foto KTP kurang jelas"
        assert _get_reason_label(ReasonCode.SELFIE_BLURRY) == "Foto selfie kurang jelas"
        assert _get_reason_label(ReasonCode.NPWP_MISMATCH) == "Data NPWP tidak cocok"
        assert _get_reason_label(ReasonCode.BANK_INFO_MISMATCH) == "Informasi bank tidak cocok"
        assert _get_reason_label(ReasonCode.KYC_STUCK) == "Proses KYC macet"
        assert _get_reason_label(ReasonCode.APPROVED_NO_FUNDING) == "KYC disetujui, belum pendanaan"
        assert _get_reason_label(ReasonCode.FUNDED_NO_FIRST_TRANSACTION) == "Sudah pendanaan, belum transaksi pertama"

    def test_get_allowed_actions(self):
        """Test _get_allowed_actions mapping per state."""
        # GUIDED_RESUBMISSION
        actions = _get_allowed_actions(RecoveryState.GUIDED_RESUBMISSION, ReasonCode.KTP_BLURRY)
        assert "resubmit_document" in actions
        assert "request_human" in actions
        assert "opt_out" in actions

        # FUNDING_GUIDANCE
        actions = _get_allowed_actions(RecoveryState.FUNDING_GUIDANCE, ReasonCode.APPROVED_NO_FUNDING)
        assert "funding_guidance" in actions
        assert "request_human" in actions
        assert "opt_out" in actions

        # FIRST_TRANSACTION_PENDING
        actions = _get_allowed_actions(RecoveryState.FIRST_TRANSACTION_PENDING, ReasonCode.FUNDED_NO_FIRST_TRANSACTION)
        assert "first_transaction_guidance" in actions
        assert "request_human" in actions
        assert "opt_out" in actions

        # HUMAN_REVIEW - only request_human and opt_out
        actions = _get_allowed_actions(RecoveryState.HUMAN_REVIEW, ReasonCode.NPWP_MISMATCH)
        assert "request_human" in actions
        assert "opt_out" in actions
        assert "resubmit_document" not in actions

        # RESOLVED - empty
        actions = _get_allowed_actions(RecoveryState.RESOLVED, ReasonCode.KTP_BLURRY)
        assert actions == []

        # OPTED_OUT - empty
        actions = _get_allowed_actions(RecoveryState.OPTED_OUT, ReasonCode.KTP_BLURRY)
        assert actions == []


class TestFallbackTemplates:
    """Test fallback templates."""

    def test_fallback_templates_all_reasons(self):
        """Test semua reason_code punya template."""
        for reason in ReasonCode:
            msg = FALLBACK_TEMPLATES.get(reason)
            assert msg is not None, f"Missing template for {reason}"
            assert isinstance(msg, str)
            assert len(msg) > 0

    def test_fallback_templates_content(self):
        """Test isi template mengandung kata kunci yang benar."""
        assert "KTP" in FALLBACK_TEMPLATES[ReasonCode.KTP_BLURRY]
        assert "selfie" in FALLBACK_TEMPLATES[ReasonCode.SELFIE_BLURRY].lower()
        assert "NPWP" in FALLBACK_TEMPLATES[ReasonCode.NPWP_MISMATCH]
        assert "bank" in FALLBACK_TEMPLATES[ReasonCode.BANK_INFO_MISMATCH].lower()
        assert "KYC" in FALLBACK_TEMPLATES[ReasonCode.KYC_STUCK]
        assert "disetujui" in FALLBACK_TEMPLATES[ReasonCode.APPROVED_NO_FUNDING].lower()
        assert "transaksi" in FALLBACK_TEMPLATES[ReasonCode.FUNDED_NO_FIRST_TRANSACTION].lower()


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
        assert resp.needs_human is False
        assert resp.is_simulation is True

    def test_agent_response_with_optional_fields(self):
        """Test AgentResponse dengan field opsional."""
        resp = AgentResponse(
            message="Test",
            action="funding_guidance",
            needs_human=True,
            is_simulation=True,
            template_key="TEST_TEMPLATE",
            action_key="funding_guidance",
        )
        assert resp.template_key == "TEST_TEMPLATE"
        assert resp.action_key == "funding_guidance"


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
        assert "simulasi" in resp.message.lower()

    def test_generate_high_fraud_risk_uses_fallback_needs_human(self):
        """Test fraud risk HIGH → fallback dengan needs_human=True."""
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

    def test_generate_kyc_stuck(self):
        """Test KYC_STUCK dengan last_known_step."""
        resp = generate_recovery_message(
            applicant_first_name="Bima",
            reason_code=ReasonCode.KYC_STUCK,
            recovery_state=RecoveryState.GUIDED_RESUBMISSION,
            fraud_risk=FraudRisk.LOW,
            last_known_step="document_upload",
        )

        assert resp.action == "resubmit_document"
        assert "Bima" in resp.message

    def test_generate_with_case_id_and_history(self):
        """Test generate dengan case_id dan conversation_history."""
        resp = generate_recovery_message(
            applicant_first_name="Bima",
            reason_code=ReasonCode.KTP_BLURRY,
            recovery_state=RecoveryState.GUIDED_RESUBMISSION,
            fraud_risk=FraudRisk.LOW,
            case_id="test-case-123",
            conversation_history=[{"direction": "outbound", "content": "Previous msg"}],
        )

        assert isinstance(resp, AgentResponse)
        assert resp.action == "resubmit_document"


class TestCreateInitialAgentMessage:
    """Test create_initial_agent_message untuk WhatsAppMessageCreate."""

    def test_create_initial_message_ktp_blurry(self):
        """Test create_initial_agent_message untuk KTP_BLURRY."""
        msg = create_initial_agent_message(
            case_id="test-case-001",
            applicant_id="test-app-001",
            applicant_first_name="Bima",
            reason_code=ReasonCode.KTP_BLURRY,
            recovery_state=RecoveryState.GUIDED_RESUBMISSION,
            fraud_risk=FraudRisk.LOW,
            last_known_step="document_upload",
        )

        from app.schemas.whatsapp_message import WhatsAppMessageCreate
        assert isinstance(msg, WhatsAppMessageCreate)
        assert msg.sender_type == "agent"
        assert msg.message_type == "text"
        assert "Bima" in msg.content
        assert msg.action_key == "resubmit_document"
        assert msg.template_key == "KTP_BLURRY_INITIAL"
        assert msg.idempotency_key == "initial-agent-test-case-001"

    def test_create_initial_message_approved_no_funding(self):
        """Test create_initial_agent_message untuk APPROVED_NO_FUNDING."""
        msg = create_initial_agent_message(
            case_id="test-case-002",
            applicant_id="test-app-002",
            applicant_first_name="Sari",
            reason_code=ReasonCode.APPROVED_NO_FUNDING,
            recovery_state=RecoveryState.FUNDING_GUIDANCE,
            fraud_risk=FraudRisk.LOW,
        )

        assert msg.action_key == "funding_guidance"
        assert msg.template_key == "APPROVED_NO_FUNDING_INITIAL"

    def test_create_initial_message_funded_no_first_tx(self):
        """Test create_initial_agent_message untuk FUNDED_NO_FIRST_TRANSACTION."""
        msg = create_initial_agent_message(
            case_id="test-case-003",
            applicant_id="test-app-003",
            applicant_first_name="Raka",
            reason_code=ReasonCode.FUNDED_NO_FIRST_TRANSACTION,
            recovery_state=RecoveryState.FIRST_TRANSACTION_PENDING,
            fraud_risk=FraudRisk.LOW,
        )

        assert msg.action_key == "first_transaction_guidance"
        assert msg.template_key == "FUNDED_NO_FIRST_TRANSACTION_INITIAL"


class TestSanitizeMessage:
    """Test message sanitization (guardrails)."""

    def test_sanitize_removes_promise_approval(self):
        """Test penghapusan promise approval."""
        from app.ai_agent import _sanitize_message
        msg = "Kamu akan disetujui dan pasti lulus"
        sanitized = _sanitize_message(msg, ReasonCode.KTP_BLURRY)
        assert "disetujui" not in sanitized.lower() or "[terhapus]" in sanitized

    def test_sanitize_removes_fraud_risk_mention(self):
        """Test penghapusan mention fraud risk."""
        from app.ai_agent import _sanitize_message
        msg = "Fraud risk kamu tinggi"
        sanitized = _sanitize_message(msg, ReasonCode.KTP_BLURRY)
        assert "fraud risk" not in sanitized.lower() or "[terhapus]" in sanitized

    def test_sanitize_removes_otp_request(self):
        """Test penghapusan request OTP/PIN."""
        from app.ai_agent import _sanitize_message
        msg = "Kirim OTP dan PIN kamu"
        sanitized = _sanitize_message(msg, ReasonCode.KTP_BLURRY)
        assert "otp" not in sanitized.lower() or "[terhapus]" in sanitized
        assert "pin" not in sanitized.lower() or "[terhapus]" in sanitized

    def test_sanitize_redirects_document_upload(self):
        """Test redirect pengiriman dokumen ke halaman resmi."""
        from app.ai_agent import _sanitize_message
        msg = "Kirim KTP kamu di sini"
        sanitized = _sanitize_message(msg, ReasonCode.KTP_BLURRY)
        assert "halaman resmi" in sanitized.lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])