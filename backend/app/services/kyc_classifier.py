"""KYC Reason Classifier - mengklasifikasi alasan gagal/macet KYC."""

from uuid import UUID

from app.schemas.kyc import (
    KYCClassification,
    KYCClassificationRequest,
    NextAction,
    ReasonCode,
    ReasonLabel,
    REASON_LABEL_MAP,
    NEXT_ACTION_MAP,
)


class KYCClassifier:
    """
    Classifier berbasis aturan untuk menentukan reason_code KYC.

    Prioritas klasifikasi (DETECTION.md 1.2):
    1. FraudShield indikasi fraud → jangan mulai recovery otomatis
    2. KTP/SELFIE_BLURRY, NPWP/BANK_MISMATCH → recovery terarah setelah FraudShield low
    3. KYC_STUCK → pengingat berdasarkan langkah terakhir
    4. APPROVED_NO_FUNDING → panduan pendanaan
    5. FUNDED_NO_FIRST_TRANSACTION → panduan transaksi pertama
    6. Data tidak cukup/konflik → needs_human_review
    """

    def __init__(self) -> None:
        self.is_simulation = True

    def classify(self, request: KYCClassificationRequest) -> KYCClassification:
        """
        Klasifikasikan alasan KYC berdasarkan data yang tersedia.

        Jika reason_code sudah diberikan (dari seed/kyc_submissions), gunakan itu.
        Jika tidak, infer dari sinyal yang tersedia.
        """
        # Jika reason_code eksplisit diberikan, gunakan langsung
        if request.reason_code:
            reason_code = request.reason_code
        else:
            reason_code = self._infer_reason_code(request)

        reason_label = REASON_LABEL_MAP.get(reason_code, "Alasan tidak dikenal")
        recommended_action = NEXT_ACTION_MAP.get(reason_code, NextAction.NEEDS_HUMAN_REVIEW)

        # Tentukan last_known_step berdasarkan reason_code atau last_event
        last_known_step = self._determine_last_step(reason_code, request.last_event)

        # Confidence berdasarkan apakah reason_code eksplisit atau di-infer
        # Jika tidak ada sinyal sama sekali (fallback), confidence rendah
        has_signals = request.reason_code or request.document_quality or request.identity_consistency or request.hours_since_last_progress or request.last_event
        confidence = 0.95 if request.reason_code else (0.7 if has_signals else 0.3)

        return KYCClassification(
            applicant_id=request.applicant_id,
            reason_code=reason_code,
            reason_label=reason_label,
            source="simulated_kyc_submission",
            last_known_step=last_known_step,
            recommended_action=recommended_action,
            confidence=confidence,
            is_simulation=self.is_simulation,
        )

    def _infer_reason_code(self, request: KYCClassificationRequest) -> ReasonCode:
        """
        Infer reason_code dari sinyal yang tersedia.
        Ini adalah fallback ketika reason_code tidak tersedia dari KYC submission.
        """
        # Cek kualitas dokumen
        if request.document_quality == "blurry":
            # Bisa KTP_BLURRY atau SELFIE_BLURRY tergantung document_type
            if request.document_type == "selfie":
                return ReasonCode.SELFIE_BLURRY
            return ReasonCode.KTP_BLURRY

        # Cek konsistensi identitas
        if request.identity_consistency == "mismatch":
            # Bisa NPWP atau BANK, default NPWP
            return ReasonCode.NPWP_MISMATCH

        # Cek macet berdasarkan waktu
        if request.hours_since_last_progress is not None:
            if request.hours_since_last_progress >= 24:
                return ReasonCode.KYC_STUCK

        # Cek status approval tanpa funding
        if request.last_event == "kyc_approved":
            return ReasonCode.APPROVED_NO_FUNDING

        # Cek status funding tanpa transaksi
        if request.last_event == "funding_completed":
            return ReasonCode.FUNDED_NO_FIRST_TRANSACTION

        # Default: data tidak cukup
        return ReasonCode.KYC_STUCK

    def _determine_last_step(self, reason_code: ReasonCode, last_event: str | None) -> str | None:
        """Tentukan langkah terakhir yang diketahui berdasarkan reason_code."""
        step_map = {
            ReasonCode.KTP_BLURRY: "document_upload",
            ReasonCode.SELFIE_BLURRY: "selfie_capture",
            ReasonCode.NPWP_MISMATCH: "npwp_verification",
            ReasonCode.BANK_INFO_MISMATCH: "bank_verification",
            ReasonCode.KYC_STUCK: "unknown",
            ReasonCode.APPROVED_NO_FUNDING: "kyc_approved",
            ReasonCode.FUNDED_NO_FIRST_TRANSACTION: "funding_completed",
        }
        return step_map.get(reason_code, last_event)


# Instance singleton untuk dependency injection
kyc_classifier = KYCClassifier()