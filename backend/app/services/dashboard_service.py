"""Dashboard Service - agregasi funnel dan report."""
from datetime import date, datetime, timezone
from uuid import UUID

from sqlalchemy import func, case
from sqlalchemy.orm import Session

from app.db.models import (
    Applicant, FunnelEvent, RecoveryCase, FraudCheck, Consent
)
from app.services.funnel_event_service import FunnelEventService


class DashboardService:
    """Service untuk dashboard funnel dan laporan dampak."""

    def __init__(self, db: Session):
        self.db = db
        self.funnel_service = FunnelEventService(db)

    def get_funnel_metrics(self, cohort: str = "simulation") -> dict:
        """Get metrik funnel dengan format sesuai schema FunnelMetricsResponse."""
        raw = self.funnel_service.get_funnel_metrics(cohort)

        # Convert to schema format - add value_state
        for stage in raw["stages"]:
            stage["value_state"] = "available" if stage["count"] > 0 else "unavailable"
            # Remove event_name as it's not in schema
            stage.pop("event_name", None)

        return raw

    def get_recovery_queue_summary(self, state: str | None = None, priority: str | None = None) -> dict:
        """Get ringkasan recovery queue by priority."""
        query = self.db.query(
            RecoveryCase.priority,
            func.count(RecoveryCase.id).label("count")
        ).filter(
            RecoveryCase.is_simulation == True,
        )

        if state:
            query = query.filter(RecoveryCase.state == state)
        if priority:
            query = query.filter(RecoveryCase.priority == priority)

        results = query.group_by(RecoveryCase.priority).all()

        summary = {"P0": 0, "P1": 0, "P2": 0, "P3": 0, "total": 0}
        for priority_val, count in results:
            if priority_val in summary:
                summary[priority_val] = count
                summary["total"] += count
        return summary

    def get_recovery_status_summary(self) -> dict:
        """Get ringkasan status recovery by reason."""
        results = self.db.query(
            RecoveryCase.reason_code,
            func.count(RecoveryCase.id).label("count")
        ).filter(
            RecoveryCase.is_simulation == True,
        ).group_by(RecoveryCase.reason_code).all()

        summary = {
            "ktp_blurry": 0,
            "npwp_mismatch": 0,
            "approved_no_funding": 0,
            "human_review": 0,
            "total_cases": 0,
        }
        for reason, count in results:
            if reason == "KTP_BLURRY":
                summary["ktp_blurry"] = count
            elif reason == "NPWP_MISMATCH":
                summary["npwp_mismatch"] = count
            elif reason == "APPROVED_NO_FUNDING":
                summary["approved_no_funding"] = count
            elif reason in ("KYC_STUCK", "SELFIE_BLURRY", "BANK_INFO_MISMATCH", "FUNDED_NO_FIRST_TRANSACTION"):
                summary["human_review"] += count
            summary["total_cases"] += count
        return summary

    def get_impact_report(
        self,
        cohort: str = "simulation",
        from_date: date | None = None,
        to_date: date | None = None,
    ) -> dict:
        """Get laporan dampak recovery."""
        # Baseline dari seed/brief
        baseline = {
            "kyc_completion_rate": {"numerator": 7, "denominator": 9, "value": 7/9, "label": "deskriptif simulasi"},
            "recovery_rate_rejected": {"numerator": 1, "denominator": 2, "value": 1/2, "label": "dihitung dari event recovery simulasi"},
            "first_transaction_rate_approved": {"numerator": 3, "denominator": 5, "value": 3/5, "label": "deskriptif simulasi"},
            "cac_per_transacting_user": {"value_idr": 166667, "label": "perhitungan dari brief, bukan hasil eksperimen"},
        }

        # After cohort - dihitung dari event jika tersedia
        # Untuk prototype, kembalikan "Belum tersedia" jika belum ada event cohort after
        after_metrics = {}
        # Check if there are funnel events for "after" cohort (simulated as same cohort for demo)
        event_count = self.db.query(func.count(FunnelEvent.id)).filter(
            FunnelEvent.cohort_label == cohort,
            FunnelEvent.is_simulation == True,
        ).scalar()

        if event_count > 0:
            # Calculate actual metrics from events
            metrics = self.funnel_service.get_funnel_metrics(cohort)
            stages = {s["event_name"]: s["count"] for s in metrics["stages"]}

            kyc_started = stages.get("kyc_started", 0)
            kyc_completed = stages.get("kyc_completed", 0)
            kyc_approved = stages.get("kyc_approved", 0)
            first_tx = stages.get("first_transaction_completed", 0)

            after_metrics = {
                "kyc_completion_rate": {
                    "numerator": kyc_completed,
                    "denominator": kyc_started,
                    "value": round(kyc_completed / kyc_started, 4) if kyc_started else None,
                    "label": "deskriptif simulasi"
                },
                "first_transaction_rate_approved": {
                    "numerator": first_tx,
                    "denominator": kyc_approved,
                    "value": round(first_tx / kyc_approved, 4) if kyc_approved else None,
                    "label": "deskriptif simulasi"
                },
            }

        return {
            "cohort": cohort,
            "period": {
                "from": from_date.isoformat() if from_date else "2026-01-01",
                "to": to_date.isoformat() if to_date else "2026-01-31",
            },
            "is_simulation": True,
            "metrics": {
                **baseline,
                **after_metrics,
            },
            "warning": "Metrik ini berasal dari data simulasi dan tidak membuktikan dampak produksi."
        }