"""API Routes untuk Funnel Events dan Metrics."""
from datetime import datetime, timezone
from uuid import UUID
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db_session, verify_applicant_ownership, get_role_context, RoleContext
from app.db.models import FunnelEvent, Applicant, RecoveryCase
from app.schemas.funnel import (
    FunnelEventCreate, FunnelEventResponse, FunnelEventName
)
from app.schemas.dashboard import FunnelMetricsResponse, FunnelStage
from app.services.funnel_event_service import FunnelEventService
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/api/v1", tags=["Funnel"])


@router.post("/simulator/webhook", response_model=FunnelEventResponse, status_code=status.HTTP_201_CREATED)
def record_funnel_event(
    event: FunnelEventCreate,
    db: Session = Depends(get_db_session),
):
    """
    Record funnel event dari simulator/webhook.
    Idempotent berdasarkan idempotency_key.
    """
    service = FunnelEventService(db)
    try:
        funnel_event = service.record_event(event)
        return FunnelEventResponse.model_validate(funnel_event)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.get("/dashboard/funnel", response_model=FunnelMetricsResponse)
def get_funnel_metrics(
    db: Session = Depends(get_db_session),
    current_user: RoleContext = Depends(get_role_context),
):
    """
    Get funnel metrics untuk dashboard (admin/marketing).
    Requires admin_marketing role.
    """
    if current_user.role not in ("admin_marketing", "cs_kyc_staff"):
        raise HTTPException(status_code=403, detail="Akses ditolak: butuh role admin_marketing atau cs_kyc_staff")

    service = DashboardService(db)
    metrics = service.get_funnel_metrics()
    return metrics


@router.get("/applicants/{applicant_id}/funnel-events", response_model=list[FunnelEventResponse])
def get_applicant_funnel_events(
    applicant_id: UUID,
    db: Session = Depends(get_db_session),
    _ownership: bool = Depends(verify_applicant_ownership),
):
    """Get funnel events untuk applicant tertentu."""
    service = FunnelEventService(db)
    events = service.get_applicant_events(applicant_id)
    return [FunnelEventResponse.model_validate(e) for e in events]


@router.post("/simulator/kyc-rejected/{applicant_id}", status_code=status.HTTP_201_CREATED)
def simulate_kyc_rejected(
    applicant_id: UUID,
    reason_code: str,
    db: Session = Depends(get_db_session),
):
    """
    Simulate KYC rejected event - creates recovery case.
    For testing/demo purposes.
    """
    from app.db.models import RecoveryCase, KycSubmission, Applicant
    from app.schemas.recovery import RecoveryState

    applicant = db.query(Applicant).filter(Applicant.id == applicant_id).first()
    if not applicant:
        raise HTTPException(status_code=404, detail="Applicant tidak ditemukan")

    # Get latest KYC submission
    kyc = db.query(KycSubmission).filter(
        KycSubmission.applicant_id == applicant_id
    ).order_by(KycSubmission.submitted_at.desc()).first()

    if not kyc:
        raise HTTPException(status_code=404, detail="KYC submission tidak ditemukan")

    # Check if recovery case already exists
    existing = db.query(RecoveryCase).filter(
        RecoveryCase.applicant_id == applicant_id,
        RecoveryCase.kyc_submission_id == kyc.id
    ).first()
    if existing:
        return {"case_id": str(existing.id), "already_exists": True}

    # Create recovery case
    case = RecoveryCase(
        applicant_id=applicant_id,
        kyc_submission_id=kyc.id,
        reason_code=reason_code,
        state=RecoveryState.DETECTED.value,
        priority="P3",
        next_action="auto_process",
        recovery_score=0.0,
        fraud_risk="low",
        is_simulation=True,
    )
    db.add(case)
    db.flush()

    # Create funnel event
    service = FunnelEventService(db)
    service.record_event(
        FunnelEventCreate(
            applicant_id=applicant_id,
            event_name=FunnelEventName.RECOVERY_STARTED,
            event_at=datetime.now(timezone.utc),
            source="simulator",
            metadata={"reason_code": reason_code},
            idempotency_key=f"recovery-started-{applicant_id}-{kyc.id}",
        )
    )

    db.commit()

    return {
        "case_id": str(case.id),
        "applicant_id": str(applicant_id),
        "reason_code": reason_code,
        "state": case.state,
        "is_simulation": True,
    }