"""API Routes untuk WhatsApp Simulator Webhook."""
from datetime import datetime, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db_session, verify_applicant_ownership
from app.db.models import (
    WhatsAppConversation, WhatsAppMessage, RecoveryCase,
    KycSubmission, Applicant, RecoveryAction, AuditLog, Consent
)
from app.schemas.whatsapp_message import (
    SimulatorWebhookRequest, SimulatorWebhookResponse,
    SimulatorWebhookEventType
)
from app.schemas.recovery import RecoveryState
from app.services.recovery_orchestrator import recovery_orchestrator
from app.services.kyc_classifier import kyc_classifier
from app.fraudshield.engine import assess_fraudshield_with_fallback
from app.services.funnel_event_service import FunnelEventService
from app.schemas.funnel import FunnelEventCreate, FunnelEventName, FunnelEventSource
from app.schemas.kyc import KYCClassificationRequest
from app.services.validation_service import ValidationService
from app.ai_agent import create_initial_agent_message
from app.scheduler.retry_guard import get_message_guard

router = APIRouter(prefix="/api/v1/simulator", tags=["WhatsApp Simulator"])


@router.post("/webhook", response_model=SimulatorWebhookResponse, status_code=status.HTTP_202_ACCEPTED)
def simulator_webhook(
    request: SimulatorWebhookRequest,
    db: Session = Depends(get_db_session),
):
    """
    Webhook tiruan untuk WhatsApp Simulator.
    Menerima event: button_clicked, document_uploaded, opt_out, message_received.
    Idempotent berdasarkan idempotency_key.
    """
    # Check idempotency
    existing = db.query(WhatsAppMessage).filter(
        WhatsAppMessage.idempotency_key == request.idempotency_key
    ).first()
    if existing:
        case = db.query(RecoveryCase).filter(
            RecoveryCase.id == existing.conversation_id
        ).first() if existing.conversation_id else None
        return SimulatorWebhookResponse(
            event_id=request.event_id,
            accepted=True,
            case_id=str(case.id) if case else None,
            case_state=case.state if case else None,
            next_action=case.next_action if case else None,
            is_simulation=True,
        )

    # Get conversation
    conversation = db.query(WhatsAppConversation).filter(
        WhatsAppConversation.id == request.conversation_id
    ).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation tidak ditemukan")

    # Get recovery case
    case = None
    if conversation.recovery_case_id:
        case = db.query(RecoveryCase).filter(
            RecoveryCase.id == conversation.recovery_case_id
        ).first()

    # Verify applicant matches
    if conversation.applicant_id != request.applicant_id:
        raise HTTPException(status_code=400, detail="Applicant ID tidak cocok dengan conversation")

    applicant = db.query(Applicant).filter(Applicant.id == request.applicant_id).first()
    if not applicant:
        raise HTTPException(status_code=404, detail="Applicant tidak ditemukan")

    next_action = None

    if request.event_type == SimulatorWebhookEventType.BUTTON_CLICKED:
        action_key = request.payload.get("action_key")

        if action_key == "resubmit_document":
            # User memilih unggah ulang
            if case:
                case.state = RecoveryState.GUIDED_RESUBMISSION.value
                case.next_action = "resubmit_document"
                next_action = "resubmit_document"

                # Recovery action
                action = RecoveryAction(
                    recovery_case_id=case.id,
                    action_type="request_resubmission",
                    from_state=RecoveryState.AGENT_CONTACTED.value,
                    to_state=RecoveryState.GUIDED_RESUBMISSION.value,
                    metadata={"action_key": action_key},
                )
                db.add(action)

        elif action_key == "request_human":
            # User meminta bantuan staf
            if case:
                case.state = RecoveryState.HUMAN_REVIEW.value
                case.priority = "P1"
                case.next_action = "needs_human_review"
                next_action = "needs_human_review"

                action = RecoveryAction(
                    recovery_case_id=case.id,
                    action_type="start_recovery",
                    from_state=case.state,
                    to_state=RecoveryState.HUMAN_REVIEW.value,
                    note="User requested human help via simulator",
                    metadata={"requested_by": "applicant"},
                )
                db.add(action)

                # Audit
                audit = AuditLog(
                    recovery_case_id=case.id,
                    applicant_id=case.applicant_id,
                    action="escalate",
                    from_state=case.state,
                    to_state=RecoveryState.HUMAN_REVIEW.value,
                    metadata={"requested_by": "applicant", "reason": "user_requested_human"},
                )
                db.add(audit)

        elif action_key == "opt_out":
            # User opt-out
            if case:
                case.state = RecoveryState.OPTED_OUT.value
                case.next_action = "opt_out"
                next_action = "opt_out"

                # Update consent
                consent = db.query(Consent).filter(
                    Consent.applicant_id == request.applicant_id,
                    Consent.consent_type == "recovery_message"
                ).first()
                if consent:
                    consent.status = "opt_out"
                    consent.recorded_at = datetime.now(timezone.utc)

                action = RecoveryAction(
                    recovery_case_id=case.id,
                    action_type="opt_out",
                    from_state=case.state,
                    to_state=RecoveryState.OPTED_OUT.value,
                    metadata={"requested_by": "applicant"},
                )
                db.add(action)

        elif action_key == "funding_guidance":
            # User memilih panduan pendanaan
            if case:
                case.state = RecoveryState.FUNDING_GUIDANCE.value
                case.next_action = "funding_guidance"
                next_action = "funding_guidance"

        elif action_key == "first_transaction_guidance":
            # User memilih panduan transaksi pertama
            if case:
                case.state = RecoveryState.FIRST_TRANSACTION_PENDING.value
                case.next_action = "first_transaction_guidance"
                next_action = "first_transaction_guidance"

    elif request.event_type == SimulatorWebhookEventType.DOCUMENT_UPLOADED:
        # Document uploaded - create inbound message
        document_type = request.payload.get("document_type", "ktp")
        file_ref = request.payload.get("file_ref", "dummy/file.jpg")

        message = WhatsAppMessage(
            id=uuid4(),
            conversation_id=conversation.id,
            applicant_id=request.applicant_id,
            direction="inbound",
            sender_type="applicant",
            message_type="document_ref",
            content=f"Uploaded {document_type}: {file_ref}",
            action_key="document_uploaded",
            template_key=None,
            delivery_status="simulated",
            idempotency_key=request.idempotency_key,
            is_simulation=True,
        )
        db.add(message)

        # Update case state
        if case:
            case.state = RecoveryState.AWAITING_RESUBMISSION.value
            case.next_action = "validate_resubmission"
            next_action = "validate_resubmission"

    elif request.event_type == SimulatorWebhookEventType.OPT_OUT:
        # Explicit opt-out
        if case:
            case.state = RecoveryState.OPTED_OUT.value
            case.next_action = "opt_out"
            next_action = "opt_out"

            consent = db.query(Consent).filter(
                Consent.applicant_id == request.applicant_id,
                Consent.consent_type == "recovery_message"
            ).first()
            if consent:
                consent.status = "opt_out"
                consent.recorded_at = datetime.now(timezone.utc)

    elif request.event_type == SimulatorWebhookEventType.MESSAGE_RECEIVED:
        # Generic message received
        message_content = request.payload.get("content", "")
        message = WhatsAppMessage(
            id=uuid4(),
            conversation_id=conversation.id,
            applicant_id=request.applicant_id,
            direction="inbound",
            sender_type="applicant",
            message_type="text",
            content=message_content,
            action_key=None,
            template_key=None,
            delivery_status="simulated",
            idempotency_key=request.idempotency_key,
            is_simulation=True,
        )
        db.add(message)

    db.flush()

    return SimulatorWebhookResponse(
        event_id=request.event_id,
        accepted=True,
        case_id=str(case.id) if case else None,
        case_state=case.state if case else None,
        next_action=next_action,
        is_simulation=True,
    )


@router.post("/auto-process/{case_id}")
def auto_process_recovery(
    case_id: UUID,
    db: Session = Depends(get_db_session),
):
    """
    Auto-process recovery: classify KYC -> FraudShield -> Recovery Decision.
    Dipanggil saat case baru dibuat atau setelah event kyc_rejected.
    Kirim pesan awal AI agent setelah keputusan recovery.
    """
    case = db.query(RecoveryCase).filter(RecoveryCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case tidak ditemukan")

    # 1. KYC Classification
    kyc_request = KYCClassificationRequest(
        applicant_id=case.applicant_id,
        kyc_submission_id=case.kyc_submission_id,
        reason_code=case.reason_code,
        is_simulation=True,
    )
    kyc_result = kyc_classifier.classify(kyc_request)

    # 2. FraudShield Assessment
    from app.schemas.fraudshield import FraudShieldRequest
    fraud_request = FraudShieldRequest(
        applicant_id=case.applicant_id,
        recovery_case_id=case.id,
        kyc_submission_id=case.kyc_submission_id,
        reason_code=case.reason_code,
        is_simulation=True,
    )
    fraud_result = assess_fraudshield_with_fallback(fraud_request)

    # 3. Recovery Decision dengan AI Agent message
    # Get applicant for first name
    applicant = db.query(Applicant).filter(Applicant.id == case.applicant_id).first()
    applicant_first_name = applicant.first_name if applicant else "Pengguna"

    # Get last_known_step from KYC classification
    last_known_step = kyc_result.last_known_step

    # Use orchestrate_with_message to get decision + AI message
    decision, agent_response = recovery_orchestrator.orchestrate_with_message(
        kyc=kyc_result,
        fraud=fraud_result,
        applicant_first_name=applicant_first_name,
        case_id=str(case_id),
        conversation_history=None,
    )

    # Update case with decision
    case.recovery_score = decision.recovery_score
    case.fraud_risk = decision.fraud_risk
    case.next_action = decision.next_action
    case.priority = _priority_from_decision(decision.decision, decision.fraud_risk)

    from app.schemas.fraudshield import FraudRisk
    fraud_risk = FraudRisk(decision.fraud_risk) if isinstance(decision.fraud_risk, str) else decision.fraud_risk
    case.state = recovery_orchestrator._map_decision_to_recovery_state(
        decision.decision, decision.next_action
    ).value

    # Record funnel event
    funnel_service = FunnelEventService(db)
    funnel_service.record_event(FunnelEventCreate(
        applicant_id=case.applicant_id,
        event_name=FunnelEventName.RECOVERY_STARTED,
        event_at=datetime.now(timezone.utc),
        source=FunnelEventSource.API,
        metadata={"reason_code": case.reason_code},
        idempotency_key=f"recovery-started-{case_id}",
    ))

    # Recovery action
    action = RecoveryAction(
        recovery_case_id=case.id,
        action_type="start_recovery",
        from_state=RecoveryState.DETECTED.value,
        to_state=case.state,
        metadata={
            "recovery_score": decision.recovery_score,
            "fraud_risk": decision.fraud_risk,
            "decision": decision.decision.value,
        },
    )
    db.add(action)

    # Audit
    audit = AuditLog(
        recovery_case_id=case.id,
        applicant_id=case.applicant_id,
        action="start_recovery",
        from_state=RecoveryState.DETECTED.value,
        to_state=case.state,
        metadata={
            "recovery_score": decision.recovery_score,
            "fraud_risk": decision.fraud_risk,
            "decision": decision.decision.value,
        },
    )
    db.add(audit)

    db.flush()

    # Send initial AI agent message if case allows it (not opted_out, human_review, resolved)
    message_sent = False
    message_response = None
    if case.state not in [RecoveryState.OPTED_OUT.value, RecoveryState.HUMAN_REVIEW.value, RecoveryState.RESOLVED.value]:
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

        # Create initial agent message
        initial_msg = create_initial_agent_message(
            case_id=str(case_id),
            applicant_id=str(case.applicant_id),
            applicant_first_name=applicant_first_name,
            reason_code=kyc_result.reason_code,
            recovery_state=recovery_orchestrator._map_decision_to_recovery_state(decision.decision, decision.next_action),
            fraud_risk=fraud_risk,
            last_known_step=last_known_step,
        )

        # Check guardrails
        guard = get_message_guard(db)
        allowed, reason = guard.check_all_guards(
            case=case,
            conversation_id=str(conversation.id),
            applicant_id=str(case.applicant_id),
            idempotency_key=initial_msg.idempotency_key,
            is_reminder=False,
        )

        if allowed:
            # Create message
            message = WhatsAppMessage(
                id=uuid4(),
                conversation_id=conversation.id,
                applicant_id=case.applicant_id,
                direction="outbound",
                sender_type="agent",
                message_type=initial_msg.message_type,
                content=initial_msg.content,
                action_key=initial_msg.action_key,
                template_key=initial_msg.template_key,
                delivery_status="simulated",
                idempotency_key=initial_msg.idempotency_key,
                is_simulation=True,
            )
            db.add(message)

            # Update case state jika detected -> agent_contacted
            if case.state == RecoveryState.DETECTED.value:
                case.state = RecoveryState.AGENT_CONTACTED.value

            # Recovery action for message
            msg_action = RecoveryAction(
                recovery_case_id=case.id,
                action_type="send_agent_message",
                from_state=RecoveryState.DETECTED.value,
                to_state=case.state,
                metadata={"template_key": initial_msg.template_key, "idempotency_key": initial_msg.idempotency_key},
            )
            db.add(msg_action)

            message_sent = True
            message_response = {
                "message_id": str(message.id),
                "content": message.content,
                "action_key": message.action_key,
                "template_key": message.template_key,
            }

    db.commit()

    return {
        "case_id": str(case_id),
        "kyc_classification": kyc_result.model_dump(),
        "fraud_assessment": fraud_result.model_dump(),
        "recovery_decision": decision.model_dump(),
        "agent_message": agent_response.__dict__ if hasattr(agent_response, '__dict__') else str(agent_response),
        "case_state": case.state,
        "initial_message_sent": message_sent,
        "initial_message": message_response,
        "is_simulation": True,
    }


@router.post("/validate-submission/{submission_id}")
def validate_submission(
    submission_id: UUID,
    request: dict,  # ValidationRequest
    db: Session = Depends(get_db_session),
):
    """Validasi ulang KYC submission simulasi."""
    validation_service = ValidationService(db)
    submission, events = validation_service.validate_submission(
        submission_id=submission_id,
        validation_result=request.get("validation_result", "passed"),
        validation_summary=request.get("validation_summary", {}),
        validated_by=request.get("validated_by", "simulation_engine"),
    )

    db.commit()

    return {
        "submission_id": str(submission_id),
        "validation_result": request.get("validation_result", "passed"),
        "kyc_status": "kyc_approved" if request.get("validation_result") == "passed" else submission.status,
        "case_state": "funding_guidance" if request.get("validation_result") == "passed" else "guided_resubmission",
        "funnel_events_created": events,
        "next_action": "funding_guidance" if request.get("validation_result") == "passed" else "resubmit_document",
        "is_simulation": True,
    }


def _priority_from_decision(decision, fraud_risk):
    """Determine priority from decision and fraud risk."""
    if fraud_risk == "high":
        return "P0"
    elif fraud_risk == "medium":
        return "P1"
    elif decision.value == "automatic_recovery":
        return "P2"
    elif decision.value == "limited_recovery":
        return "P2"
    else:
        return "P3"