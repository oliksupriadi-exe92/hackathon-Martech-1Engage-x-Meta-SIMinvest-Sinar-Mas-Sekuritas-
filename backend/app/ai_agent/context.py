"""Context builder untuk AI Agent.

Mengubah output Recovery Orchestrator menjadi context minimum
yang dikirim ke AI Agent (sesuai DETECTION.md 6.2).
"""

from uuid import UUID
from typing import Optional
from pydantic import BaseModel

from app.schemas.kyc import ReasonCode, NEXT_ACTION_MAP, REASON_LABEL_MAP
from app.schemas.recovery import RecoveryState
from app.schemas.fraudshield import FraudRisk


class AgentContext(BaseModel):
    """Context minimum untuk AI Agent (DETECTION.md 6.2)."""

    applicant_first_name: str
    reason_code: ReasonCode
    last_known_step: Optional[str] = None
    allowed_actions: list[str]
    fraud_risk_for_routing_only: FraudRisk
    conversation_language: str = "id-ID"
    is_simulation: bool = True
    case_id: Optional[UUID] = None
    recovery_state: Optional[RecoveryState] = None


def build_agent_context(
    *,
    applicant_first_name: str,
    reason_code: ReasonCode,
    recovery_state: RecoveryState,
    fraud_risk: FraudRisk,
    case_id: Optional[UUID] = None,
    last_known_step: Optional[str] = None,
) -> AgentContext:
    """Bangun context AI Agent dari data recovery case.

    Args:
        applicant_first_name: Nama depan pendaftar (dari users.full_name)
        reason_code: Kode alasan dari klasifikasi KYC
        recovery_state: State recovery case saat ini
        fraud_risk: Hasil FraudShield assessment (hanya untuk routing internal)
        case_id: ID recovery case (opsional)
        last_known_step: Langkah terakhir yang diketahui dari funnel events

    Returns:
        AgentContext yang siap dikirim ke AI Agent
    """
    # Tentukan allowed_actions berdasarkan recovery_state dan reason_code
    allowed_actions = _get_allowed_actions(recovery_state, reason_code)

    return AgentContext(
        applicant_first_name=applicant_first_name,
        reason_code=reason_code,
        last_known_step=last_known_step,
        allowed_actions=allowed_actions,
        fraud_risk_for_routing_only=fraud_risk,
        conversation_language="id-ID",
        is_simulation=True,
        case_id=case_id,
        recovery_state=recovery_state,
    )


def _get_allowed_actions(recovery_state: RecoveryState, reason_code: ReasonCode) -> list[str]:
    """Tentukan action yang diizinkan berdasarkan state dan reason_code.

    Actions sesuai DETECTION.md 6.3 system prompt output:
    - resubmit_document
    - funding_guidance
    - first_transaction_guidance
    - request_human
    - opt_out
    - none
    """
    base_actions = ["request_human", "opt_out"]

    # State-based actions
    if recovery_state in (RecoveryState.GUIDED_RESUBMISSION, RecoveryState.AWAITING_RESUBMISSION):
        base_actions.insert(0, "resubmit_document")
    elif recovery_state == RecoveryState.FUNDING_GUIDANCE:
        base_actions.insert(0, "funding_guidance")
    elif recovery_state == RecoveryState.FIRST_TRANSACTION_PENDING:
        base_actions.insert(0, "first_transaction_guidance")
    elif recovery_state == RecoveryState.HUMAN_REVIEW:
        # Di human_review, action utamanya request_human (sudah ada di base)
        pass
    elif recovery_state == RecoveryState.REVALIDATION_PENDING:
        # Menunggu validasi, tidak ada action pengguna
        return ["none"]
    elif recovery_state == RecoveryState.RESOLVED:
        return ["none"]
    elif recovery_state == RecoveryState.OPTED_OUT:
        return ["none"]

    return base_actions


def get_reason_label(reason_code: ReasonCode) -> str:
    """Ambil label tampilan untuk reason_code."""
    return REASON_LABEL_MAP.get(reason_code, reason_code.value)


def get_recommended_action(reason_code: ReasonCode) -> str:
    """Ambil recommended action dari NEXT_ACTION_MAP."""
    from app.schemas.kyc import NextAction
    action = NEXT_ACTION_MAP.get(reason_code, NextAction.NEEDS_HUMAN_REVIEW)
    return action.value
