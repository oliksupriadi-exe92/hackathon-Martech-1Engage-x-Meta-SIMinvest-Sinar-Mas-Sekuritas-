"""Rule engine FraudShield - evaluasi sinyal risiko identitas (simulasi)."""

from app.schemas.fraudshield import (
    FraudClassification,
    FraudNextAction,
    FraudRisk,
    FraudSignal,
    FraudTriggerCode,
    FraudShieldRequest,
)


class FraudShieldRules:
    """
    Rule-based FraudShield untuk MVP.

    Prinsip (DETECTION.md 3.3):
    - Satu rule tidak cukup untuk menyatakan identitas palsu
    - Sinyal harus disertai kode, sumber data, timestamp
    - Field kosong tidak otomatis dianggap mismatch
    - Shared device, perubahan data, gagal unggah bisa punya alasan sah
    - Tidak menampilkan label internal ke pengguna
    - Jika engine gagal → classification=needs_more_information, next_action=needs_human_review
    """

    def __init__(self) -> None:
        self.rule_version = "demo-rules-1"
        self.is_simulation = True

    def evaluate(self, request: FraudShieldRequest) -> tuple[list[FraudSignal], FraudTriggerCode | None]:
        """
        Evaluasi semua rule dan kembalikan daftar sinyal + trigger code utama.
        """
        signals: list[FraudSignal] = []

        # Rule 1: IDENTITY_FIELDS_INCONSISTENT
        if request.identity_field_conflict_count > 0:
            signals.append(FraudSignal(
                code=FraudTriggerCode.IDENTITY_FIELDS_INCONSISTENT,
                description="Field identitas (nama/tanggal lahir) berbeda antar unggahan",
                source="kyc_submission_comparison",
                severity="warning" if request.identity_field_conflict_count == 1 else "critical",
            ))

        # Rule 2: MANY_APPLICANTS_ONE_DEVICE
        if request.device_applicant_count > 1:
            signals.append(FraudSignal(
                code=FraudTriggerCode.MANY_APPLICANTS_ONE_DEVICE,
                description=f"Satu device terkait {request.device_applicant_count} pendaftar",
                source="device_fingerprint_simulation",
                severity="info" if request.device_applicant_count <= 2 else "warning",
            ))

        # Rule 3: REPEATED_RESUBMISSION_FAILURE
        if request.resubmission_count >= 2:
            signals.append(FraudSignal(
                code=FraudTriggerCode.REPEATED_RESUBMISSION_FAILURE,
                description=f"Gagal resubmission {request.resubmission_count} kali dengan alasan identitas/data",
                source="kyc_submission_history",
                severity="warning" if request.resubmission_count == 2 else "critical",
            ))

        # Rule 4: DOCUMENT_FIELDS_CHANGE_REPEATEDLY
        # Deteksi dari kyc_submissions.validation_summary atau field terpisah
        # Untuk MVP, gunakan flag dari request
        if request.identity_field_conflict_count >= 2 and request.resubmission_count >= 1:
            signals.append(FraudSignal(
                code=FraudTriggerCode.DOCUMENT_FIELDS_CHANGE_REPEATEDLY,
                description="Field identitas berubah pada beberapa resubmission",
                source="kyc_submission_history",
                severity="warning",
            ))

        # Rule 5: KYC_RESULT_CONFLICT
        if request.kyc_result_conflict:
            signals.append(FraudSignal(
                code=FraudTriggerCode.KYC_RESULT_CONFLICT,
                description="Hasil KYC provider bertentangan dengan data internal",
                source="kyc_provider_validation",
                severity="critical",
            ))

        # Rule 6: UNUSUAL_RECOVERY_PATTERN
        # Untuk MVP: jika banyak case recovery dibuka/diubah pola tidak lazim
        # Skip untuk MVP sederhana

        # Tentukan trigger code utama (prioritas: critical > warning > info)
        trigger_code = self._determine_primary_trigger(signals)

        return signals, trigger_code

    def classify_fraud_risk(self, signals: list[FraudSignal], reason_code: str | None = None) -> FraudRisk:
        """
        Klasifikasikan fraud_risk berdasarkan kombinasi sinyal.

        Logika (DETECTION.md 3.4):
        - No signals + quality reason_code → LOW
        - No signals + non-quality reason_code → LOW (but classification will be needs_more_information)
        - Multiple identity signals → HIGH
        - Single identity signal → MEDIUM
        - Only quality signals → LOW
        """
        if not signals:
            return FraudRisk.LOW

        # Hitung sinyal identitas (bukan kualitas)
        identity_signals = [
            FraudTriggerCode.IDENTITY_FIELDS_INCONSISTENT,
            FraudTriggerCode.MANY_APPLICANTS_ONE_DEVICE,
            FraudTriggerCode.REPEATED_RESUBMISSION_FAILURE,
            FraudTriggerCode.DOCUMENT_FIELDS_CHANGE_REPEATEDLY,
            FraudTriggerCode.KYC_RESULT_CONFLICT,
        ]

        identity_signal_count = sum(1 for s in signals if s.code in identity_signals)

        if identity_signal_count >= 2:
            return FraudRisk.HIGH
        elif identity_signal_count == 1:
            return FraudRisk.MEDIUM
        else:
            return FraudRisk.LOW

    def _determine_primary_trigger(self, signals: list[FraudSignal]) -> FraudTriggerCode | None:
        """Tentukan trigger code utama berdasarkan severity."""
        if not signals:
            return None

        severity_order = {"critical": 3, "warning": 2, "info": 1}
        return max(signals, key=lambda s: severity_order.get(s.severity, 0)).code


    def determine_classification_and_action(
        self,
        signals: list[FraudSignal],
        fraud_risk: FraudRisk,
        reason_code: str | None = None,
    ) -> tuple[FraudClassification, FraudNextAction]:
        """
        Tentukan klasifikasi dan next_action berdasarkan sinyal dan fraud_risk.

        Pseudocode dari DETECTION.md 3.4:
        if data insufficient:
            classification = needs_more_information, next_action = needs_human_review
        elif has_multiple_identity_signals:
            classification = possible_identity_fraud_indicator, next_action = needs_human_review
        elif only_quality_or_simple_mismatch:
            classification = correctable_data_issue, next_action = automatic_recovery
        else:
            classification = needs_more_information, next_action = needs_human_review
        """
        identity_signals = [
            FraudTriggerCode.IDENTITY_FIELDS_INCONSISTENT,
            FraudTriggerCode.MANY_APPLICANTS_ONE_DEVICE,
            FraudTriggerCode.REPEATED_RESUBMISSION_FAILURE,
            FraudTriggerCode.DOCUMENT_FIELDS_CHANGE_REPEATEDLY,
            FraudTriggerCode.KYC_RESULT_CONFLICT,
        ]

        identity_signal_count = sum(1 for s in signals if s.code in identity_signals)
        quality_only = all(s.code not in identity_signals for s in signals)

        # Quality-related reason codes yang bisa auto-recovery
        # APPROVED_NO_FUNDING dan FUNDED_NO_FIRST_TRANSACTION juga auto-recovery saat fraud_risk=LOW
        quality_reason_codes = ("KTP_BLURRY", "SELFIE_BLURRY", "NPWP_MISMATCH", "BANK_INFO_MISMATCH",
                                "APPROVED_NO_FUNDING", "FUNDED_NO_FIRST_TRANSACTION")
        is_quality_reason = reason_code in quality_reason_codes if reason_code else False

        if not signals:
            # Tidak ada sinyal fraud: cek apakah reason_code adalah quality issue
            if is_quality_reason:
                return FraudClassification.CORRECTABLE_DATA_ISSUE, FraudNextAction.AUTOMATIC_RECOVERY
            # Tidak ada sinyal dan bukan quality reason → data insufficient
            return FraudClassification.NEEDS_MORE_INFORMATION, FraudNextAction.NEEDS_HUMAN_REVIEW

        # Cek simple mismatch (NPWP/BANK) - quality_only tapi ada reason_code mismatch
        simple_mismatch = is_quality_reason and identity_signal_count == 0

        if identity_signal_count >= 2:
            return FraudClassification.POSSIBLE_IDENTITY_FRAUD_INDICATOR, FraudNextAction.NEEDS_HUMAN_REVIEW
        elif identity_signal_count == 1:
            return FraudClassification.POSSIBLE_IDENTITY_FRAUD_INDICATOR, FraudNextAction.NEEDS_HUMAN_REVIEW
        elif quality_only or simple_mismatch:
            return FraudClassification.CORRECTABLE_DATA_ISSUE, FraudNextAction.AUTOMATIC_RECOVERY
        else:
            return FraudClassification.NEEDS_MORE_INFORMATION, FraudNextAction.NEEDS_HUMAN_REVIEW


fraudshield_rules = FraudShieldRules()