"""API Routes untuk Recovery Cases."""
from datetime import datetime, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db_session, require_staff, verify_applicant_ownership
from app.db.models import (
    RecoveryCase, KycSubmission, FraudCheck, WhatsAppConversation,
    WhatsAppMessage, RecoveryAction, AuditLog, Applicant, Consent
)
from app.schemas.recovery import RecoveryState
from app.schemas.recovery_queue import (
    EscalateRequest, EscalateResponse, StaffDecisionRequest, StaffDecisionResponse,
    TakeOverRequest, TakeOverResponse
)
from app.schemas.whatsapp_message import WhatsAppMessageCreate, WhatsAppMessageResponse
from app.services.recovery_orchestrator import recovery_orchestrator
from app.services.kyc_classifier import kyc_classifier
from app.fraudshield.engine import assess_fraudshield_with_fallback
from app.services.recovery_queue_service import RecoveryQueueService
from app.services.audit_service import AuditService
from app.services.funnel_event_service import FunnelEventService
from app.scheduler.retry_guard import get_message_guard

router = APIRouter(prefix="/api/v1/recovery-cases", tags=["Recovery Cases"])


@router.get("/{case_id}", response_model=dict)
def get_recovery_case(
    case_id: UUID,
    role_ctx=Depends(require_staff),
    db: Session = Depends(get_db_session),
):
    """Detail recovery case dengan KYC, FraudShield, conversation, messages, audit."""
    case = db.query(RecoveryCase).filter(RecoveryCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case tidak ditemukan")

    # Verify access
    verify_applicant_ownership(case.applicant_id, role_ctx, db)

    # Applicant
    applicant = db.query(Applicant).filter(Applicant.id == case.applicant_id).first()

    # Latest KYC submission
    kyc_submission = db.query(KycSubmission).filter(
        KycSubmission.id == case.kyc_submission_id
    ).first() if case.kyc_submission_id else None

    # Fraud check
    fraud_check = db.query(FraudCheck).filter(
        FraudCheck.recovery_case_id == case.id
    ).order_by(FraudCheck.checked_at.desc()).first()

    # Conversation & messages
    conversation = db.query(WhatsAppConversation).filter(
        WhatsAppConversation.recovery_case_id == case.id
    ).first()

    messages = []
    if conversation:
        messages = db.query(WhatsAppMessage).filter(
            WhatsAppMessage.conversation_id == conversation.id
        ).order_by(WhatsAppMessage.sent_at).all()

    # Audit
    audit_service = AuditService(db)
    audit = audit_service.get_case_audit(case_id)

    # Build response
    return {
        "case": {
            "id": str(case.id),
            "case_ref": case.case_ref,
            "applicant_id": str(case.applicant_id),
            "reason_code": case.reason_code,
            "state": case.state,
            "priority": case.priority,
            "recovery_score": case.recovery_score,
            "fraud_risk": case.fraud_risk,
            "next_action": case.next_action,
            "is_simulation": case.is_simulation,
        },
        "applicant": {
            "external_ref": applicant.external_ref if applicant else None,
            "first_name": applicant.first_name if applicant else None,
            "status": applicant.status if applicant else None,
        },
        "latest_kyc_submission": {
            "reason_code": kyc_submission.reason_code,
            "document_type": kyc_submission.document_type,
            "validation_summary": kyc_submission.validation_summary,
        } if kyc_submission else None,
        "fraud_check": {
            "classification": fraud_check.classification,
            "fraud_trigger_code": fraud_check.fraud_trigger_code,
            "fraud_risk": fraud_check.fraud_risk,
            "signals": fraud_check.signals,
            "next_action": fraud_check.next_action,
            "is_simulation": fraud_check.is_simulation,
        } if fraud_check else None,
        "conversation": {
            "id": str(conversation.id),
            "channel": conversation.channel,
            "status": conversation.status,
            "is_simulation": conversation.is_simulation,
        } if conversation else None,
        "messages": [
            {
                "id": str(m.id),
                "direction": m.direction,
                "sender_type": m.sender_type,
                "message_type": m.message_type,
                "content": m.content,
                "action_key": m.action_key,
                "template_key": m.template_key,
                "delivery_status": m.delivery_status,
                "sent_at": m.sent_at.isoformat() if m.sent_at else None,
            }
            for m in messages
        ],
        "audit": audit,
        "is_simulation": True,
    }


@router.post("/{case_id}/messages", response_model=WhatsAppMessageResponse, status_code=status.HTTP_201_CREATED)
def send_message(
    case_id: UUID,
    request: WhatsAppMessageCreate,
    role_ctx=Depends(require_staff),
    db: Session = Depends(get_db_session),
):
    """Kirim pesan agent/staff ke simulator.

    Guardrails (DETECTION.md 6.4):
    - Cek consent sebelum kirim
    - Cek case state (blokir jika opted_out, resolved, human_review)
    - Cek idempotency key
    - Cek batas frekuensi pesan (max 1 initial, max 1 reminder, max 3 total before staff)
    """
    case = db.query(RecoveryCase).filter(RecoveryCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case tidak ditemukan")

    verify_applicant_ownership(case.applicant_id, role_ctx, db)

    # Get or create conversation
    conversation = db.query(WhatsAppConversation).filter(
        WhatsAppConversation.recovery_case_id == case_id
    ).first()

    if not conversation:
        conversation = WhatsAppConversation(
            id=uuid4(),
            applicant_id=case.applicant_id,
            recovery_case_id=case_id,
            channel="whatsapp_simulator",
            status="open",
            is_simulation=True,
        )
        db.add(conversation)
        db.flush()

    # Message guardrails
    guard = get_message_guard(db)
    applicant_id_str = str(case.applicant_id)
    is_reminder = request.template_key and "REMINDER" in request.template_key.upper()

    allowed, reason = guard.check_all_guards(
        case=case,
        conversation_id=str(conversation.id),
        applicant_id=applicant_id_str,
        idempotency_key=request.idempotency_key,
        is_reminder=is_reminder,
    )

    if not allowed:
        raise HTTPException(
            status_code=429,
            detail=f"Message blocked by guardrail: {reason}"
        )

    # Create message
    message = WhatsAppMessage(
        id=uuid4(),
        conversation_id=conversation.id,
        applicant_id=case.applicant_id,
        direction="outbound",
        sender_type=request.sender_type,
        message_type=request.message_type,
        content=request.content,
        action_key=request.action_key,
        template_key=request.template_key,
        delivery_status="simulated",
        idempotency_key=request.idempotency_key,
        is_simulation=True,
    )
    db.add(message)

    # Update case state jika detected -> agent_contacted
    if case.state == RecoveryState.DETECTED.value:
        case.state = RecoveryState.AGENT_CONTACTED.value

    # Recovery action
    action = RecoveryAction(
        recovery_case_id=case.id,
        action_type="send_agent_message",
        from_state=RecoveryState.DETECTED.value,
        to_state=case.state,
        metadata={"template_key": request.template_key, "idempotency_key": request.idempotency_key},
    )
    db.add(action)

    db.flush()

    return WhatsAppMessageResponse(
        message_id=str(message.id),
        case_id=str(case_id),
        delivery_status="simulated",
        case_state=case.state,
        is_simulation=True,
    )


@router.post("/{case_id}/escalate", response_model=EscalateResponse, status_code=status.HTTP_201_CREATED)
def escalate_case(
    case_id: UUID,
    request: EscalateRequest,
    role_ctx=Depends(require_staff),
    db: Session = Depends(get_db_session),
):
    """Eskalasi case ke staf (state -> human_review)."""
    case = db.query(RecoveryCase).filter(RecoveryCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case tidak ditemukan")

    verify_applicant_ownership(case.applicant_id, role_ctx, db)

    # Check idempotency
    from sqlalchemy import cast, String
    existing_action = db.query(RecoveryAction).filter(
        RecoveryAction.recovery_case_id == case_id,
        cast(RecoveryAction.metadata["idempotency_key"], String) == request.idempotency_key
    ).first()
    if existing_action:
        return EscalateResponse(
            case_id=case_id,
            state=case.state,
            priority=case.priority,
            queue="cs_kyc",
            user_message_mode="neutral_review_message",
            is_simulation=True,
        )

    queue_service = RecoveryQueueService(db)
    updated_case = queue_service.escalate_case(case_id, request)

    db.commit()

    return EscalateResponse(
        case_id=case_id,
        state=updated_case.state,
        priority=updated_case.priority,
        queue="cs_kyc",
        user_message_mode="neutral_review_message",
        is_simulation=True,
    )


@router.post("/{case_id}/decision", response_model=StaffDecisionResponse)
def staff_decision(
    case_id: UUID,
    request: StaffDecisionRequest,
    role_ctx=Depends(require_staff),
    db: Session = Depends(get_db_session),
):
    """Keputusan staf pada case human_review."""
    case = db.query(RecoveryCase).filter(RecoveryCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case tidak ditemukan")

    if case.state != "human_review":
        raise HTTPException(status_code=400, detail="Keputusan staf hanya untuk case human_review")

    verify_applicant_ownership(case.applicant_id, role_ctx, db)

    # Check idempotency
    from sqlalchemy import cast, String
    existing_action = db.query(RecoveryAction).filter(
        RecoveryAction.recovery_case_id == case_id,
        cast(RecoveryAction.metadata["idempotency_key"], String) == request.idempotency_key
    ).first()
    if existing_action:
        return StaffDecisionResponse(
            case_id=case_id,
            decision=request.decision,
            case_state=case.state,
            next_action=case.next_action,
            audit_log_created=True,
            decided_at=datetime.now(timezone.utc),
            is_simulation=True,
        )

    queue_service = RecoveryQueueService(db)
    updated_case = queue_service.staff_decision(case_id, request)

    db.commit()

    return StaffDecisionResponse(
        case_id=case_id,
        decision=request.decision,
        case_state=updated_case.state,
        next_action=updated_case.next_action,
        audit_log_created=True,
        decided_at=datetime.now(timezone.utc),
        is_simulation=True,
    )


@router.post("/{case_id}/take-over", response_model=TakeOverResponse)
def take_over(
    case_id: UUID,
    request: TakeOverRequest,
    role_ctx=Depends(require_staff),
    db: Session = Depends(get_db_session),
):
    """Staf mengambil alih case."""
    case = db.query(RecoveryCase).filter(RecoveryCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case tidak ditemukan")

    verify_applicant_ownership(case.applicant_id, role_ctx, db)

    queue_service = RecoveryQueueService(db)
    updated_case = queue_service.take_over(case_id, request)

    db.commit()

    return TakeOverResponse(
        case_id=case_id,
        assigned_to=request.staff_user_id,
        case_state=updated_case.state,
        is_simulation=True,
    )