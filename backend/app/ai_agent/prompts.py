"""System prompt dan fallback templates untuk AI Agent (DETECTION.md 6.3, 6.5)."""

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


# System prompt kanonik dari DETECTION.md 6.3
SYSTEM_PROMPT = """Anda adalah SIM Recovery Agent untuk prototype SIMinvest.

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


# Fallback templates dari DETECTION.md 6.5
FALLBACK_TEMPLATES: dict[str, str] = {
    "KTP_BLURRY": (
        "Foto KTP kamu belum cukup jelas. Silakan unggah ulang melalui "
        "halaman resmi SIMinvest. Pilih Bantuan staf jika masih mengalami kendala."
    ),
    "SELFIE_BLURRY": (
        "Selfie kamu belum cukup jelas. Silakan ambil ulang di tempat terang "
        "melalui halaman resmi SIMinvest."
    ),
    "KYC_STUCK": (
        "Proses KYC kamu belum selesai. Kamu dapat melanjutkan dari langkah "
        "terakhir atau meminta Bantuan staf."
    ),
    "APPROVED_NO_FUNDING": (
        "KYC kamu sudah disetujui pada simulasi ini. Kami dapat memandu "
        "langkah pendanaan melalui alur resmi SIMinvest."
    ),
    "FUNDED_NO_FIRST_TRANSACTION": (
        "Kami dapat memandu langkah transaksi pertama melalui alur resmi "
        "SIMinvest. Jika perlu, pilih Bantuan staf."
    ),
    # Template untuk human review / fraud risk tinggi
    "HUMAN_REVIEW": (
        "Kami perlu meninjau kembali data KYC kamu sebelum proses dapat dilanjutkan. "
        "Untuk keamanan, proses pemulihan otomatis dihentikan sementara. "
        "Seorang staf akan membantu meninjau langkah berikutnya."
    ),
    # Template default/generic
    "DEFAULT": (
        "Terima kasih telah menghubungi SIMinvest. Staf kami akan membantu "
        "meninjau kasus kamu. Silakan tunggu bantuan dari tim kami."
    ),
}


# Action mapping dari reason_code ke action default
REASON_TO_DEFAULT_ACTION: dict[str, str] = {
    "KTP_BLURRY": "resubmit_document",
    "SELFIE_BLURRY": "resubmit_document",
    "NPWP_MISMATCH": "request_human",
    "BANK_INFO_MISMATCH": "request_human",
    "KYC_STUCK": "resubmit_document",
    "APPROVED_NO_FUNDING": "funding_guidance",
    "FUNDED_NO_FIRST_TRANSACTION": "first_transaction_guidance",
}


class AgentResponse(BaseModel):
    """Response terstruktur dari AI Agent."""
    model_config = ConfigDict(extra="forbid")

    message: str
    action: Literal[
        "resubmit_document",
        "funding_guidance",
        "first_transaction_guidance",
        "request_human",
        "opt_out",
        "none"
    ]
    needs_human: bool
    is_simulation: bool = True


def get_fallback_message(reason_code: str) -> str:
    """Ambil template fallback berdasarkan reason_code."""
    return FALLBACK_TEMPLATES.get(reason_code, FALLBACK_TEMPLATES["DEFAULT"])


def get_fallback_action(reason_code: str) -> str:
    """Ambil default action berdasarkan reason_code."""
    return REASON_TO_DEFAULT_ACTION.get(reason_code, "request_human")


def build_fallback_response(
    reason_code: str,
    applicant_first_name: str = "",
    needs_human: bool = False,
) -> AgentResponse:
    """Bangun response fallback tanpa memanggil AI provider.

    Args:
        reason_code: Kode alasan KYC
        applicant_first_name: Nama depan untuk personalisasi (opsional)
        needs_human: Apakah butuh eskalasi ke manusia

    Returns:
        AgentResponse dengan template fallback
    """
    message = get_fallback_message(reason_code)

    # Personalisasi sederhana dengan nama depan
    if applicant_first_name and "{first_name}" not in message:
        message = f"Hai {applicant_first_name}, {message}"

    action = get_fallback_action(reason_code)

    # Override action jika needs_human
    if needs_human:
        action = "request_human"
        message = get_fallback_message("HUMAN_REVIEW")
        if applicant_first_name:
            message = f"Hai {applicant_first_name}, {message}"

    return AgentResponse(
        message=message,
        action=action,
        needs_human=needs_human,
        is_simulation=True,
    )
