"""API Routes untuk Applicants."""
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db_session, require_staff, verify_applicant_ownership
from app.schemas.applicant import ApplicantFilterParams, ApplicantListResponse, ApplicantResponse
from app.services.applicant_service import ApplicantService
from app.services.recovery_orchestrator import recovery_orchestrator
from app.services.funnel_event_service import FunnelEventService
from app.fraudshield.engine import assess_fraudshield_with_fallback
from app.services.kyc_classifier import KYCClassifier, kyc_classifier
from app.schemas.kyc import KYCClassificationRequest

router = APIRouter(prefix="/api/v1/applicants", tags=["Applicants"])


@router.get("", response_model=ApplicantListResponse)
def list_applicants(
    status: str | None = Query(None),
    reason_code: str | None = Query(None),
    priority: str | None = Query(None),
    fraud_risk: str | None = Query(None),
    recovery_state: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    role_ctx=Depends(require_staff),
    db: Session = Depends(get_db_session),
):
    """Daftar pendaftar dengan filter (staf/admin)."""
    params = ApplicantFilterParams(
        status=status,
        reason_code=reason_code,
        priority=priority,
        fraud_risk=fraud_risk,
        recovery_state=recovery_state,
        page=page,
        page_size=page_size,
    )
    service = ApplicantService(db)
    items, total = service.get_applicants(params)
    return ApplicantListResponse(
        items=items,
        page=page,
        page_size=page_size,
        total=total,
        is_simulation=True,
    )


@router.get("/{applicant_id}", response_model=ApplicantResponse)
def get_applicant(
    applicant_id: UUID,
    role_ctx=Depends(require_staff),
    db: Session = Depends(get_db_session),
):
    """Detail applicant (staf/admin)."""
    applicant = verify_applicant_ownership(applicant_id, role_ctx, db)
    return ApplicantResponse.model_validate(applicant)


@router.post("/{applicant_id}/kyc/resubmissions", status_code=status.HTTP_201_CREATED)
def submit_resubmission(
    applicant_id: UUID,
    request: dict,  # ResubmissionCreate dari schema
    role_ctx=Depends(require_staff),  # bisa applicant atau staf
    db: Session = Depends(get_db_session),
):
    """Submit unggahan ulang KYC dummy."""
    from app.db.models import KycSubmission, Applicant, FunnelEvent
    from app.services.funnel_event_service import FunnelEventService
    from app.schemas.funnel import FunnelEventCreate, FunnelEventName, FunnelEventSource
    from app.db.models import RecoveryCase
    from app.schemas.recovery import RecoveryState
    from datetime import datetime, timezone
    from uuid import uuid4
    import traceback
    import sys

    try:
        applicant = verify_applicant_ownership(applicant_id, role_ctx, db)

        # Get latest attempt_no
        latest = db.query(KycSubmission).filter(
            KycSubmission.applicant_id == applicant_id
        ).order_by(KycSubmission.attempt_no.desc()).first()

        attempt_no = (latest.attempt_no + 1) if latest else 1

        submission = KycSubmission(
            id=uuid4(),
            applicant_id=applicant_id,
            attempt_no=attempt_no,
            status="submitted",
            document_type=request.get("document_type"),
            file_ref=request.get("file_ref"),
            validation_summary={},
            submitted_at=datetime.now(timezone.utc),
            is_simulation=True,
        )
        db.add(submission)

        # Record funnel event
        funnel_service = FunnelEventService(db)
        funnel_service.record_event(FunnelEventCreate(
            applicant_id=applicant_id,
            event_name=FunnelEventName.KYC_RESUBMITTED,
            event_at=datetime.now(timezone.utc),
            source=FunnelEventSource.SIMULATOR,
            metadata={"attempt_no": attempt_no},
            cohort_label="simulation",
            idempotency_key=request.get("idempotency_key", f"resubmit-{applicant_id}-{attempt_no}"),
            is_simulation=True,
        ))

        # Update recovery case jika ada
        case = db.query(RecoveryCase).filter(
            RecoveryCase.applicant_id == applicant_id,
            RecoveryCase.state.in_(["guided_resubmission", "awaiting_resubmission", "revalidation_pending"])
        ).first()

        if case:
            case.state = RecoveryState.REVALIDATION_PENDING.value
            case.next_action = "validate_resubmission"
            case.kyc_submission_id = submission.id

        db.commit()

        return {
            "submission_id": str(submission.id),
            "applicant_id": str(applicant_id),
            "attempt_no": attempt_no,
            "status": "submitted",
            "reason_code": None,
            "next_action": "validate_resubmission",
            "is_simulation": True,
        }
    except Exception as e:
        print(f"ERROR in submit_resubmission: {e}", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        sys.stderr.flush()
        raise


@router.post("/{applicant_id}/classify")
def classify_applicant(
    applicant_id: UUID,
    request: KYCClassificationRequest,
    role_ctx=Depends(require_staff),
    db: Session = Depends(get_db_session),
):
    """Klasifikasi alasan KYC untuk applicant."""
    verify_applicant_ownership(applicant_id, role_ctx, db)
    request.applicant_id = applicant_id
    result = kyc_classifier.classify(request)
    return result