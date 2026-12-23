"""API Routes untuk Server-Sent Events (SSE) - Real-time updates."""
import asyncio
import json
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_db_session, get_role_context, RoleContext
from app.db.models import RecoveryCase, WhatsAppMessage, AuditLog
from app.schemas.recovery_queue import RecoveryQueueItem

router = APIRouter(prefix="/api/v1/stream", tags=["Real-time Stream"])


async def event_generator(
    request: Request,
    db: Session,
    user_role: str,
    case_id: str = None,
) -> AsyncGenerator[str, None]:
    """
    Generator untuk SSE events.
    Kirim update setiap 2 detik selama connection terbuka.
    """
    last_case_update = None
    last_message_count = 0
    last_audit_count = 0

    try:
        while True:
            # Check if client disconnected
            if await request.is_disconnected():
                break

            data = {}

            if case_id:
                # Stream specific case updates
                case = db.query(RecoveryCase).filter(RecoveryCase.id == case_id).first()
                if case:
                    # Check for case state changes
                    if case.updated_at != last_case_update:
                        last_case_update = case.updated_at
                        data["case"] = {
                            "id": str(case.id),
                            "state": case.state,
                            "next_action": case.next_action,
                            "priority": case.priority,
                            "recovery_score": case.recovery_score,
                            "fraud_risk": case.fraud_risk,
                        }

                    # Check for new messages
                    msg_count = db.query(WhatsAppMessage).filter(
                        WhatsAppMessage.conversation_id == case.id
                    ).count() if case.conversation_id else 0
                    if msg_count > last_message_count:
                        last_message_count = msg_count
                        messages = db.query(WhatsAppMessage).filter(
                            WhatsAppMessage.conversation_id == case.id
                        ).order_by(WhatsAppMessage.created_at.desc()).limit(5).all()
                        data["messages"] = [
                            {
                                "id": str(m.id),
                                "direction": m.direction,
                                "sender_type": m.sender_type,
                                "content": m.content,
                                "created_at": m.created_at.isoformat() if m.created_at else None,
                            }
                            for m in messages
                        ]

                    # Check for new audit logs
                    audit_count = db.query(AuditLog).filter(
                        AuditLog.recovery_case_id == case.id
                    ).count()
                    if audit_count > last_audit_count:
                        last_audit_count = audit_count
                        audits = db.query(AuditLog).filter(
                            AuditLog.recovery_case_id == case.id
                        ).order_by(AuditLog.created_at.desc()).limit(5).all()
                        data["audits"] = [
                            {
                                "id": str(a.id),
                                "action": a.action,
                                "from_state": a.from_state,
                                "to_state": a.to_state,
                                "created_at": a.created_at.isoformat() if a.created_at else None,
                            }
                            for a in audits
                        ]

            else:
                # Stream queue summary (for staff dashboard)
                if user_role in ("cs_kyc_staff", "admin_marketing"):
                    cases = db.query(RecoveryCase).filter(
                        RecoveryCase.state.in_(["detected", "agent_contacted", "guided_resubmission", "awaiting_resubmission", "human_review", "funding_guidance", "first_transaction_pending"])
                    ).order_by(RecoveryCase.priority, RecoveryCase.created_at.desc()).limit(20).all()

                    data["queue"] = [
                        {
                            "id": str(c.id),
                            "applicant_id": str(c.applicant_id),
                            "state": c.state,
                            "priority": c.priority,
                            "reason_code": c.reason_code,
                            "next_action": c.next_action,
                            "recovery_score": c.recovery_score,
                            "fraud_risk": c.fraud_risk,
                            "updated_at": c.updated_at.isoformat() if c.updated_at else None,
                        }
                        for c in cases
                    ]

            if data:
                yield f"data: {json.dumps(data)}\n\n"

            await asyncio.sleep(2)

    except asyncio.CancelledError:
        pass
    except Exception as e:
        yield f"data: {json.dumps({'error': str(e)})}\n\n"


@router.get("/recovery-cases")
def stream_recovery_cases(
    request: Request,
    db: Session = Depends(get_db_session),
    current_user: RoleContext = Depends(get_role_context),
    case_id: str = Query(None, description="Optional specific case ID to stream"),
):
    """
    SSE endpoint untuk real-time recovery case updates.
    - case_id: stream specific case (applicant or staff)
    - no case_id: stream queue summary (staff only)
    """
    if current_user.role not in ("investment_user", "cs_kyc_staff", "admin_marketing"):
        raise HTTPException(status_code=403, detail="Akses ditolak")

    # If specific case_id, verify ownership for investment_user
    if case_id and current_user.role == "investment_user":
        case = db.query(RecoveryCase).filter(RecoveryCase.id == case_id).first()
        if not case or str(case.applicant_id) != current_user.user_id:
            raise HTTPException(status_code=403, detail="Akses ditolak: bukan milik Anda")

    return StreamingResponse(
        event_generator(request, db, current_user.role, case_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/dashboard-metrics")
def stream_dashboard_metrics(
    request: Request,
    db: Session = Depends(get_db_session),
    current_user: RoleContext = Depends(get_role_context),
):
    """
    SSE endpoint untuk real-time dashboard metrics (admin_marketing only).
    """
    if current_user.role != "admin_marketing":
        raise HTTPException(status_code=403, detail="Akses ditolak: butuh role admin_marketing")

    async def metrics_generator() -> AsyncGenerator[str, None]:
        last_funnel_update = None
        last_queue_update = None

        try:
            while True:
                if await request.is_disconnected():
                    break

                data = {}

                # Funnel metrics would come from materialized view or cached
                # For now, send placeholder
                data["funnel"] = {
                    "install": 100,
                    "homepage_visit": 42,
                    "kyc_started": 9,
                    "kyc_completed": 7,
                    "kyc_approved": 6,
                    "first_transaction": 3,
                }

                # Queue summary
                from app.services.dashboard_service import DashboardService
                service = DashboardService(db)
                queue = service.get_recovery_queue_summary()
                data["queue"] = queue.model_dump()

                yield f"data: {json.dumps(data)}\n\n"
                await asyncio.sleep(5)

        except asyncio.CancelledError:
            pass

    return StreamingResponse(
        metrics_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )