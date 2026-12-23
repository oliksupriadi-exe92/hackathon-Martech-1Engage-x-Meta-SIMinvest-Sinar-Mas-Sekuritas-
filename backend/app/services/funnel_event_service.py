"""Funnel Event Service - simpan dan query event funnel."""
from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.models import FunnelEvent, Applicant
from app.schemas.funnel import FunnelEventCreate, FunnelEventName


class FunnelEventService:
    """Service untuk mencatat dan mengquery event funnel."""

    def __init__(self, db: Session):
        self.db = db

    def record_event(self, event: FunnelEventCreate) -> FunnelEvent:
        """
        Catat event funnel dengan idempotency key.
        Jika idempotency_key sudah ada, kembalikan event yang sudah ada.
        """
        existing = self.db.query(FunnelEvent).filter(
            FunnelEvent.idempotency_key == event.idempotency_key
        ).first()
        if existing:
            return existing

        db_event = FunnelEvent(
            id=uuid4(),
            applicant_id=event.applicant_id,
            event_name=event.event_name.value,
            event_at=event.event_at,
            source=event.source.value,
            metadata=event.metadata,
            cohort_label=event.cohort_label,
            idempotency_key=event.idempotency_key,
            is_simulation=event.is_simulation,
        )
        self.db.add(db_event)
        self.db.flush()

        # Update applicant status berdasarkan event
        self._update_applicant_status(event.applicant_id, event.event_name)

        return db_event

    def _update_applicant_status(self, applicant_id: UUID, event_name: FunnelEventName):
        """Update status applicant berdasarkan event funnel terbaru."""
        applicant = self.db.query(Applicant).filter(Applicant.id == applicant_id).first()
        if not applicant:
            return

        # Mapping event_name ke applicant status
        status_map = {
            FunnelEventName.INSTALL: "installed",
            FunnelEventName.HOMEPAGE_VIEWED: "homepage_viewed",
            FunnelEventName.KYC_STARTED: "kyc_started",
            FunnelEventName.KYC_COMPLETED: "kyc_completed",
            FunnelEventName.KYC_REJECTED: "kyc_rejected",
            FunnelEventName.KYC_RESUBMITTED: "kyc_resubmitted",
            FunnelEventName.KYC_APPROVED: "kyc_approved",
            FunnelEventName.FUNDING_STARTED: "funding_started",
            FunnelEventName.FIRST_TRANSACTION_PENDING: "first_transaction_pending",
            FunnelEventName.FIRST_TRANSACTION_COMPLETED: "first_transaction_completed",
            FunnelEventName.OPTED_OUT: "opted_out",
            FunnelEventName.RECOVERY_RESOLVED: "resolved",
        }

        new_status = status_map.get(event_name)
        if new_status and new_status != applicant.status:
            applicant.status = new_status
            applicant.updated_at = datetime.now(timezone.utc)

    def get_funnel_metrics(self, cohort: str = "simulation") -> dict:
        """Hitung metrik funnel dari event (distinct applicant per event)."""
        # Query distinct applicant count per event_name
        results = self.db.query(
            FunnelEvent.event_name,
            func.count(func.distinct(FunnelEvent.applicant_id)).label("count")
        ).filter(
            FunnelEvent.cohort_label == cohort,
            FunnelEvent.is_simulation == True
        ).group_by(FunnelEvent.event_name).all()

        metrics = {row.event_name: row.count for row in results}

        # Urutan funnel standar
        funnel_order = [
            ("install", "installs"),
            ("homepage_viewed", "homepage_viewers"),
            ("kyc_started", "kyc_started"),
            ("kyc_completed", "kyc_completed"),
            ("kyc_approved", "kyc_approved"),
            ("first_transaction_completed", "first_transaction_completed"),
        ]

        # Build stages dengan denominator dan rate
        stages = []
        prev_count = None
        for event_name, label in funnel_order:
            count = metrics.get(event_name, 0)
            denominator = prev_count
            rate = None
            if denominator and denominator > 0:
                rate = round(count / denominator, 4)
            stages.append({
                "name": label.replace("_", " "),
                "event_name": event_name,
                "count": count,
                "denominator": denominator,
                "rate": rate,
            })
            prev_count = count

        return {
            "cohort": cohort,
            "stages": stages,
            "definitions": {
                "rate": "count tahap saat ini dibagi denominator tahap sebelumnya",
                "source": "distinct applicants dari funnel_events"
            }
        }

    def get_applicant_events(self, applicant_id: UUID) -> list[FunnelEvent]:
        """Get semua event untuk satu applicant."""
        return self.db.query(FunnelEvent).filter(
            FunnelEvent.applicant_id == applicant_id
        ).order_by(FunnelEvent.event_at).all()