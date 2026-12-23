"""AI Agent untuk SIM Recovery Agent.

Menggabungkan context builder, system prompt, dan fallback templates.
Menghasilkan pesan/action yang diizinkan berdasarkan DETECTION.md.
"""

import json
import logging
from typing import Optional
from uuid import UUID

from app.ai_agent.context import AgentContext, build_agent_context
from app.ai_agent.prompts import (
    SYSTEM_PROMPT,
    AgentResponse,
    build_fallback_response,
)
from app.schemas.kyc import ReasonCode
from app.schemas.recovery import RecoveryState
from app.schemas.fraudshield import FraudRisk

logger = logging.getLogger(__name__)


class SIMRecoveryAgent:
    """AI Agent untuk recovery KYC dan aktivasi transaksi pertama.

    Agent ini:
    - Menerima context terstruktur dari Recovery Orchestrator
    - Menghasilkan pesan dan action yang diizinkan
    - Menggunakan fallback templates ketika AI provider tidak tersedia
    - Tidak mengubah state database langsung
    """

    def __init__(self, ai_provider: str = "fallback", ai_api_key: str = ""):
        self.ai_provider = ai_provider
        self.ai_api_key = ai_api_key
        self._available = ai_provider != "fallback" and bool(ai_api_key)

    @property
    def is_available(self) -> bool:
        """Cek apakah AI provider tersedia."""
        return self._available

    def generate_message(
        self,
        *,
        applicant_first_name: str,
        reason_code: ReasonCode,
        recovery_state: RecoveryState,
        fraud_risk: FraudRisk,
        case_id: Optional[UUID] = None,
        last_known_step: Optional[str] = None,
        conversation_history: Optional[list[dict]] = None,
    ) -> AgentResponse:
        """Generate pesan recovery untuk pendaftar.

        Args:
            applicant_first_name: Nama depan pendaftar
            reason_code: Alasan gagal/macet KYC
            recovery_state: State recovery case saat ini
            fraud_risk: Hasil FraudShield assessment (routing only)
            case_id: ID recovery case
            last_known_step: Langkah terakhir dari funnel events
            conversation_history: Riwayat percakapan (opsional, untuk context)

        Returns:
            AgentResponse dengan message, action, needs_human
        """
        # Bangun context
        context = build_agent_context(
            applicant_first_name=applicant_first_name,
            reason_code=reason_code,
            recovery_state=recovery_state,
            fraud_risk=fraud_risk,
            case_id=case_id,
            last_known_step=last_known_step,
        )

        # Jika fraud risk tinggi atau human_review, gunakan fallback langsung
        if fraud_risk == FraudRisk.HIGH or recovery_state == RecoveryState.HUMAN_REVIEW:
            logger.info(
                "Using fallback for high fraud risk or human_review state",
                extra={"case_id": str(case_id) if case_id else None, "fraud_risk": fraud_risk.value}
            )
            return build_fallback_response(
                reason_code=reason_code.value,
                applicant_first_name=applicant_first_name,
                needs_human=True,
            )

        # Coba AI provider jika tersedia
        if self.is_available:
            try:
                return self._call_ai_provider(context, conversation_history)
            except Exception as e:
                logger.warning(
                    "AI provider failed, using fallback",
                    extra={"error": str(e), "case_id": str(case_id) if case_id else None}
                )

        # Fallback default
        logger.info("Using fallback template", extra={"case_id": str(case_id) if case_id else None})
        return build_fallback_response(
            reason_code=reason_code.value,
            applicant_first_name=applicant_first_name,
            needs_human=False,
        )

    def _call_ai_provider(
        self,
        context: AgentContext,
        conversation_history: Optional[list[dict]] = None,
    ) -> AgentResponse:
        """Panggil AI provider (placeholder untuk integrasi nyata).

        Untuk prototype, selalu fallback karena AI_PROVIDER=fallback di config.
        Implementasi nyata akan memanggil API Meta Business Agent / LLM di sini.
        """
        # Placeholder: implementasi nyata akan memanggil LLM API
        # dengan SYSTEM_PROMPT + context + conversation_history
        # dan mem-parse JSON response ke AgentResponse

        # Untuk prototype, gunakan fallback
        return build_fallback_response(
            reason_code=context.reason_code.value,
            applicant_first_name=context.applicant_first_name,
            needs_human=False,
        )


# Singleton instance (diinisialisasi dari config)
_agent_instance: Optional[SIMRecoveryAgent] = None


def get_agent() -> SIMRecoveryAgent:
    """Dapatkan instance AI Agent singleton."""
    global _agent_instance
    if _agent_instance is None:
        from app.core.config import get_settings
        settings = get_settings()
        _agent_instance = SIMRecoveryAgent(
            ai_provider=settings.AI_PROVIDER,
            ai_api_key=settings.AI_API_KEY,
        )
    return _agent_instance


def generate_recovery_message(
    *,
    applicant_first_name: str,
    reason_code: ReasonCode,
    recovery_state: RecoveryState,
    fraud_risk: FraudRisk,
    case_id: Optional[UUID] = None,
    last_known_step: Optional[str] = None,
    conversation_history: Optional[list[dict]] = None,
) -> AgentResponse:
    """Entry point untuk generate pesan recovery (digunakan oleh orchestrator/API).

    Wrapper sederhana yang menggunakan singleton agent.
    """
    agent = get_agent()
    return agent.generate_message(
        applicant_first_name=applicant_first_name,
        reason_code=reason_code,
        recovery_state=recovery_state,
        fraud_risk=fraud_risk,
        case_id=case_id,
        last_known_step=last_known_step,
        conversation_history=conversation_history,
    )
