"""AI Agent Service untuk SIM Recovery Agent.

Menyusun pesan personal per reason_code dengan system prompt dan guardrails
dari DETECTION.md. Fallback berbasis template jika AI API key tidak tersedia.
"""

import os
import json
from typing import Literal, Optional
from uuid import uuid4
from datetime import datetime, timezone

from app.schemas.kyc import ReasonCode
from app.schemas.recovery import RecoveryState
from app.schemas.fraudshield import FraudRisk
from app.schemas.whatsapp_message import WhatsAppMessageCreate


class AgentResponse:
    """Response dari AI Agent."""
    def __init__(
        self,
        message: str,
        action: Literal[
            "resubmit_document",
            "funding_guidance",
            "first_transaction_guidance",
            "request_human",
            "opt_out",
            "none"
        ],
        needs_human: bool = False,
        is_simulation: bool = True,
        template_key: Optional[str] = None,
        action_key: Optional[str] = None,
    ):
        self.message = message
        self.action = action
        self.needs_human = needs_human
        self.is_simulation = is_simulation
        self.template_key = template_key
        self.action_key = action_key


# Fallback templates dari DETECTION.md 6.5
FALLBACK_TEMPLATES: dict[ReasonCode, str] = {
    ReasonCode.KTP_BLURRY: (
        "Foto KTP kamu belum cukup jelas. Silakan unggah ulang melalui "
        "halaman resmi SIMinvest. Pilih Bantuan staf jika masih mengalami kendala."
    ),
    ReasonCode.SELFIE_BLURRY: (
        "Selfie kamu belum cukup jelas. Silakan ambil ulang di tempat terang "
        "melalui halaman resmi SIMinvest."
    ),
    ReasonCode.KYC_STUCK: (
        "Proses KYC kamu belum selesai. Kamu dapat melanjutkan dari langkah "
        "terakhir atau meminta Bantuan staf."
    ),
    ReasonCode.APPROVED_NO_FUNDING: (
        "KYC kamu sudah disetujui pada simulasi ini. Kami dapat memandu "
        "langkah pendanaan melalui alur resmi SIMinvest."
    ),
    ReasonCode.FUNDED_NO_FIRST_TRANSACTION: (
        "Kami dapat memandu langkah transaksi pertama melalui alur resmi "
        "SIMinvest. Jika perlu, pilih Bantuan staf."
    ),
    ReasonCode.NPWP_MISMATCH: (
        "Data NPWP kamu belum cocok dengan data pendaftaran. Periksa kembali "
        "penulisan data, lalu kirim ulang melalui halaman resmi SIMinvest. "
        "Jangan kirim nomor lengkap di chat."
    ),
    ReasonCode.BANK_INFO_MISMATCH: (
        "Informasi bank kamu belum cocok dengan data pendaftaran. Silakan "
        "periksa kembali melalui halaman resmi SIMinvest. Untuk keamanan, "
        "jangan kirim PIN atau password lewat chat."
    ),
}

# Mapping action_key per reason_code untuk initial message
INITIAL_ACTION_KEYS: dict[ReasonCode, str] = {
    ReasonCode.KTP_BLURRY: "resubmit_document",
    ReasonCode.SELFIE_BLURRY: "resubmit_document",
    ReasonCode.NPWP_MISMATCH: "resubmit_document",
    ReasonCode.BANK_INFO_MISMATCH: "resubmit_document",
    ReasonCode.KYC_STUCK: "resubmit_document",
    ReasonCode.APPROVED_NO_FUNDING: "funding_guidance",
    ReasonCode.FUNDED_NO_FIRST_TRANSACTION: "first_transaction_guidance",
}

# Mapping template_key per reason_code
TEMPLATE_KEYS: dict[ReasonCode, str] = {
    ReasonCode.KTP_BLURRY: "KTP_BLURRY_INITIAL",
    ReasonCode.SELFIE_BLURRY: "SELFIE_BLURRY_INITIAL",
    ReasonCode.NPWP_MISMATCH: "NPWP_MISMATCH_INITIAL",
    ReasonCode.BANK_INFO_MISMATCH: "BANK_INFO_MISMATCH_INITIAL",
    ReasonCode.KYC_STUCK: "KYC_STUCK_INITIAL",
    ReasonCode.APPROVED_NO_FUNDING: "APPROVED_NO_FUNDING_INITIAL",
    ReasonCode.FUNDED_NO_FIRST_TRANSACTION: "FUNDED_NO_FIRST_TRANSACTION_INITIAL",
}


def _build_system_prompt() -> str:
    """Build system prompt dari DETECTION.md 6.3."""
    return """Anda adalah SIM Recovery Agent untuk prototype SIMinvest.

Tugas:
1. Bantu pendaftar memahami langkah pemulihan KYC atau langkah menuju transaksi pertama.
2. Gunakan hanya reason_code, last_known_step, allowed_actions, dan fakta yang diberikan.
3. Gunakan Bahasa Indonesia yang singkat, ramah, netral, dan tidak menghakimi.
4. Jelaskan masalah sebagai "data perlu diperbaiki" atau "proses perlu ditinjau".
5. Jangan pernah menjanjikan persetujuan KYC, pendanaan berhasil, atau transaksi berhasil.
6. Jangan mengungkap Fraud Risk, sinyal FraudShield, atau dugaan pemalsuan kepada pengguna.
7. Jangan meminta OTP, PIN, password, secret, atau kode keamanan.
8. Jangan meminta KTP/selfie/data rekening lengkap melalui chat; arahkan ke halaman resmi yang tersedia.
9. Hormati opt-out. Jika pengguna memilih berhenti, balas konfirmasi singkat dan jangan menawarkan follow-up otomatis.
10. Hanya tawarkan aksi yang ada dalam allowed_actions.
11. Jika pengguna meminta manusia, pilih action request_human.
12. Jika context tidak cukup, katakan bahwa kasus akan dibantu staf dan jangan menebak.
13. Jika is_simulation=true, gunakan disclaimer singkat bahwa ini adalah simulasi.

Output JSON saja:
{
  "message": "...",
  "action": "resubmit_document | funding_guidance | first_transaction_guidance | request_human | opt_out | none",
  "needs_human": true,
  "is_simulation": true
}"""


def _build_user_prompt(
    applicant_first_name: str,
    reason_code: ReasonCode,
    recovery_state: RecoveryState,
    fraud_risk: FraudRisk,
    case_id: Optional[str],
    last_known_step: Optional[str],
    conversation_history: Optional[list[dict]],
) -> str:
    """Build user prompt dengan context terstruktur."""
    # Tentukan allowed_actions berdasarkan recovery_state
    allowed_actions = _get_allowed_actions(recovery_state, reason_code)

    context = {
        "applicant_first_name": applicant_first_name,
        "reason_code": reason_code.value,
        "reason_label": _get_reason_label(reason_code),
        "last_known_step": last_known_step,
        "allowed_actions": allowed_actions,
        "fraud_risk_for_routing_only": fraud_risk.value if hasattr(fraud_risk, 'value') else str(fraud_risk),
        "conversation_language": "id-ID",
        "is_simulation": True,
        "case_id": case_id,
        "recovery_state": recovery_state.value,
    }

    if conversation_history:
        context["conversation_history"] = conversation_history[-5:]  # Last 5 messages

    return f"Context:\n{json.dumps(context, ensure_ascii=False, indent=2)}"


def _get_allowed_actions(recovery_state: RecoveryState, reason_code: ReasonCode) -> list[str]:
    """Get allowed actions based on recovery state."""
    base_actions = ["request_human", "opt_out"]

    if recovery_state in (RecoveryState.AGENT_CONTACTED, RecoveryState.GUIDED_RESUBMISSION, RecoveryState.AWAITING_RESUBMISSION):
        return ["resubmit_document"] + base_actions
    elif recovery_state == RecoveryState.FUNDING_GUIDANCE:
        return ["funding_guidance"] + base_actions
    elif recovery_state == RecoveryState.FIRST_TRANSACTION_PENDING:
        return ["first_transaction_guidance"] + base_actions
    elif recovery_state == RecoveryState.HUMAN_REVIEW:
        return ["request_human", "opt_out"]
    elif recovery_state == RecoveryState.OPTED_OUT:
        return []
    elif recovery_state == RecoveryState.RESOLVED:
        return []
    else:
        # DETECTED or other
        if reason_code in (ReasonCode.APPROVED_NO_FUNDING,):
            return ["funding_guidance"] + base_actions
        elif reason_code == ReasonCode.FUNDED_NO_FIRST_TRANSACTION:
            return ["first_transaction_guidance"] + base_actions
        else:
            return ["resubmit_document"] + base_actions


def _get_reason_label(reason_code: ReasonCode) -> str:
    """Get human-readable reason label."""
    labels = {
        ReasonCode.KTP_BLURRY: "Foto KTP kurang jelas",
        ReasonCode.SELFIE_BLURRY: "Foto selfie kurang jelas",
        ReasonCode.NPWP_MISMATCH: "Data NPWP tidak cocok",
        ReasonCode.BANK_INFO_MISMATCH: "Informasi bank tidak cocok",
        ReasonCode.KYC_STUCK: "Proses KYC macet",
        ReasonCode.APPROVED_NO_FUNDING: "KYC disetujui, belum pendanaan",
        ReasonCode.FUNDED_NO_FIRST_TRANSACTION: "Sudah pendanaan, belum transaksi pertama",
    }
    return labels.get(reason_code, reason_code.value)


def _call_ai_api(prompt: str) -> Optional[dict]:
    """Call AI API (OpenAI compatible). Returns None if unavailable."""
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("AI_API_KEY")
    api_base = os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
    model = os.getenv("AI_MODEL", "gpt-4o-mini")

    if not api_key:
        return None

    try:
        import requests
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": _build_system_prompt()},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.3,
            "max_tokens": 500,
            "response_format": {"type": "json_object"},
        }
        response = requests.post(
            f"{api_base}/chat/completions",
            headers=headers,
            json=payload,
            timeout=10,
        )
        if response.status_code == 200:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            return json.loads(content)
    except Exception:
        pass
    return None


def generate_recovery_message(
    applicant_first_name: str,
    reason_code: ReasonCode,
    recovery_state: RecoveryState,
    fraud_risk: FraudRisk,
    case_id: Optional[str] = None,
    last_known_step: Optional[str] = None,
    conversation_history: Optional[list[dict]] = None,
) -> AgentResponse:
    """
    Generate recovery message using AI Agent or fallback template.

    Args:
        applicant_first_name: Nama depan applicant
        reason_code: Kode alasan KYC gagal/macet
        recovery_state: State recovery case saat ini
        fraud_risk: Fraud risk untuk routing (tidak diekspos ke user)
        case_id: ID case untuk referensi
        last_known_step: Langkah terakhir yang diketahui (untuk KYC_STUCK)
        conversation_history: Riwayat percakapan (opsional)

    Returns:
        AgentResponse dengan message, action, dan metadata
    """
    # Build user prompt
    user_prompt = _build_user_prompt(
        applicant_first_name=applicant_first_name,
        reason_code=reason_code,
        recovery_state=recovery_state,
        fraud_risk=fraud_risk,
        case_id=case_id,
        last_known_step=last_known_step,
        conversation_history=conversation_history,
    )

    # Try AI API
    ai_result = _call_ai_api(user_prompt)

    if ai_result:
        # Validate AI response
        message = ai_result.get("message", "").strip()
        action = ai_result.get("action", "none")
        needs_human = ai_result.get("needs_human", False)

        # Validate action is in allowed_actions
        allowed = _get_allowed_actions(recovery_state, reason_code)
        if action not in allowed and action != "none":
            action = "none"

        # Sanitize message - remove any forbidden content
        message = _sanitize_message(message, reason_code)

        # Ensure simulation disclaimer
        if not any(kw in message.lower() for kw in ["simulasi", "simulation"]):
            message += " (Ini adalah simulasi.)"

        return AgentResponse(
            message=message,
            action=action,
            needs_human=needs_human,
            is_simulation=True,
            template_key=TEMPLATE_KEYS.get(reason_code),
            action_key=INITIAL_ACTION_KEYS.get(reason_code),
        )

    # Fallback to template
    template = FALLBACK_TEMPLATES.get(reason_code, "Kami akan membantu memproses kasus Anda. Silakan hubungi staf untuk bantuan lebih lanjut.")

    # Determine if needs_human based on fraud_risk and recovery_state
    needs_human = False
    if fraud_risk == FraudRisk.HIGH or recovery_state == RecoveryState.HUMAN_REVIEW:
        needs_human = True
        action = "request_human"
    else:
        action = _get_fallback_action(reason_code, recovery_state)

    message = f"Hai {applicant_first_name}, {template} (Ini adalah simulasi.)"

    return AgentResponse(
        message=message,
        action=action,
        needs_human=needs_human,
        is_simulation=True,
        template_key=TEMPLATE_KEYS.get(reason_code),
        action_key=INITIAL_ACTION_KEYS.get(reason_code),
    )


def _get_fallback_action(reason_code: ReasonCode, recovery_state: RecoveryState) -> str:
    """Get fallback action based on reason_code and state."""
    allowed = _get_allowed_actions(recovery_state, reason_code)

    if reason_code in (ReasonCode.APPROVED_NO_FUNDING,) and "funding_guidance" in allowed:
        return "funding_guidance"
    elif reason_code == ReasonCode.FUNDED_NO_FIRST_TRANSACTION and "first_transaction_guidance" in allowed:
        return "first_transaction_guidance"
    elif "resubmit_document" in allowed:
        return "resubmit_document"
    return "none"


def _sanitize_message(message: str, reason_code: ReasonCode) -> str:
    """Sanitize message to enforce guardrails."""
    # Remove any promises of approval
    forbidden_phrases = [
        "akan disetujui", "pasti disetujui", "jaminan disetujui",
        "pendanaan berhasil", "transaksi berhasil", "pastilulus",
        "fraud risk", "fraudshield", "indikasi fraud", "pemalsuan",
        "otp", "pin", "password", "secret", "kode keamanan",
    ]

    sanitized = message
    for phrase in forbidden_phrases:
        # Case insensitive replace
        import re
        sanitized = re.sub(re.escape(phrase), "[terhapus]", sanitized, flags=re.IGNORECASE)

    # Remove any request for full KTP/selfie/bank account via chat
    if "kirim ktp" in sanitized.lower() or "kirim selfie" in sanitized.lower() or "kirim nomor rekening" in sanitized.lower():
        sanitized = re.sub(r"kirim.*?(ktp|selfie|nomor rekening).*?", "unggah melalui halaman resmi", sanitized, flags=re.IGNORECASE)

    return sanitized.strip()


def create_initial_agent_message(
    case_id: str,
    applicant_id: str,
    applicant_first_name: str,
    reason_code: ReasonCode,
    recovery_state: RecoveryState,
    fraud_risk: FraudRisk,
    last_known_step: Optional[str] = None,
) -> WhatsAppMessageCreate:
    """
    Create WhatsAppMessageCreate for initial agent message.
    Used by auto_process_recovery to send first message after decision.
    """
    agent_response = generate_recovery_message(
        applicant_first_name=applicant_first_name,
        reason_code=reason_code,
        recovery_state=recovery_state,
        fraud_risk=fraud_risk,
        case_id=case_id,
        last_known_step=last_known_step,
        conversation_history=None,
    )

    return WhatsAppMessageCreate(
        sender_type="agent",
        message_type="text",
        content=agent_response.message,
        action_key=agent_response.action_key,
        template_key=agent_response.template_key,
        idempotency_key=f"initial-agent-{case_id}",
    )