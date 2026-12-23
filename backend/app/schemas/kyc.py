"""Skema Pydantic untuk klasifikasi alasan KYC."""

from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ReasonCode(str, Enum):
    """Kode alasan gagal/macet KYC (kanonik dari DETECTION.md)."""
    KTP_BLURRY = "KTP_BLURRY"
    SELFIE_BLURRY = "SELFIE_BLURRY"
    NPWP_MISMATCH = "NPWP_MISMATCH"
    BANK_INFO_MISMATCH = "BANK_INFO_MISMATCH"
    KYC_STUCK = "KYC_STUCK"
    APPROVED_NO_FUNDING = "APPROVED_NO_FUNDING"
    FUNDED_NO_FIRST_TRANSACTION = "FUNDED_NO_FIRST_TRANSACTION"


class ReasonLabel(str, Enum):
    """Label tampilan untuk reason_code."""
    KTP_BLURRY = "Foto KTP kurang jelas"
    SELFIE_BLURRY = "Foto selfie kurang jelas"
    NPWP_MISMATCH = "Data NPWP tidak cocok"
    BANK_INFO_MISMATCH = "Informasi bank tidak cocok"
    KYC_STUCK = "Proses KYC macet"
    APPROVED_NO_FUNDING = "Disetujui belum mendanai"
    FUNDED_NO_FIRST_TRANSACTION = "Sudah mendanai belum transaksi"


REASON_LABEL_MAP = {
    ReasonCode.KTP_BLURRY: ReasonLabel.KTP_BLURRY,
    ReasonCode.SELFIE_BLURRY: ReasonLabel.SELFIE_BLURRY,
    ReasonCode.NPWP_MISMATCH: ReasonLabel.NPWP_MISMATCH,
    ReasonCode.BANK_INFO_MISMATCH: ReasonLabel.BANK_INFO_MISMATCH,
    ReasonCode.KYC_STUCK: ReasonLabel.KYC_STUCK,
    ReasonCode.APPROVED_NO_FUNDING: ReasonLabel.APPROVED_NO_FUNDING,
    ReasonCode.FUNDED_NO_FIRST_TRANSACTION: ReasonLabel.FUNDED_NO_FIRST_TRANSACTION,
}


class NextAction(str, Enum):
    """Tindakan berikutnya setelah klasifikasi."""
    GUIDED_RESUBMISSION = "guided_resubmission"
    FUNDING_GUIDANCE = "funding_guidance"
    FIRST_TRANSACTION_GUIDANCE = "first_transaction_guidance"
    NEEDS_HUMAN_REVIEW = "needs_human_review"
    REQUEST_HUMAN = "request_human"


NEXT_ACTION_MAP = {
    ReasonCode.KTP_BLURRY: NextAction.GUIDED_RESUBMISSION,
    ReasonCode.SELFIE_BLURRY: NextAction.GUIDED_RESUBMISSION,
    ReasonCode.NPWP_MISMATCH: NextAction.NEEDS_HUMAN_REVIEW,  # Perlu verifikasi manual
    ReasonCode.BANK_INFO_MISMATCH: NextAction.NEEDS_HUMAN_REVIEW,  # Perlu verifikasi manual
    ReasonCode.KYC_STUCK: NextAction.GUIDED_RESUBMISSION,
    ReasonCode.APPROVED_NO_FUNDING: NextAction.FUNDING_GUIDANCE,
    ReasonCode.FUNDED_NO_FIRST_TRANSACTION: NextAction.FIRST_TRANSACTION_GUIDANCE,
}


class KYCClassification(BaseModel):
    """Hasil klasifikasi alasan KYC."""
    model_config = ConfigDict(extra="forbid")

    applicant_id: UUID
    reason_code: ReasonCode
    reason_label: str
    source: str = "simulated_kyc_submission"
    last_known_step: str | None = None
    recommended_action: NextAction
    confidence: float = 0.9  # Confidence score 0-1
    is_simulation: bool = True


class KYCClassificationRequest(BaseModel):
    """Request untuk klasifikasi KYC."""
    model_config = ConfigDict(extra="forbid")

    applicant_id: UUID
    kyc_submission_id: UUID | None = None
    reason_code: ReasonCode | None = None  # Jika None, classifier menentukan dari data
    document_quality: str | None = None  # "blurry", "clear"
    document_type: str | None = None  # "ktp", "selfie" - untuk membedakan KTP_BLURRY vs SELFIE_BLURRY
    identity_consistency: str | None = None  # "consistent", "mismatch"
    last_event: str | None = None
    hours_since_last_progress: float | None = None
    is_simulation: bool = True