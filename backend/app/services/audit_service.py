"""Audit Service - audit trail untuk state/action."""
from uuid import UUID

from sqlalchemy.orm import Session

from app.db.models import AuditLog, RecoveryAction, WhatsAppMessage, FunnelEvent


class AuditService:
    """Service untuk mengambil audit trail."""

    def __init__(self, db: Session):
        self.db = db

    def get_case_audit(self, case_id: UUID, limit: int = 50) -> list[dict]:
        """Get audit log untuk case."""
        logs = self.db.query(AuditLog).filter(
            AuditLog.recovery_case_id == case_id
        ).order_by(AuditLog.created_at.desc()).limit(limit).all()

        return [
            {
                "id": str(log.id),
                "action": log.action,
                "from_state": log.from_state,
                "to_state": log.to_state,
                "actor_user_id": str(log.actor_user_id) if log.actor_user_id else None,
                "metadata": log.metadata,
                "created_at": log.created_at.isoformat() if log.created_at else None,
            }
            for log in logs
        ]

    def get_applicant_audit(self, applicant_id: UUID, limit: int = 50) -> list[dict]:
        """Get audit log untuk applicant."""
        logs = self.db.query(AuditLog).filter(
            AuditLog.applicant_id == applicant_id
        ).order_by(AuditLog.created_at.desc()).limit(limit).all()

        return [
            {
                "id": str(log.id),
                "action": log.action,
                "from_state": log.from_state,
                "to_state": log.to_state,
                "actor_user_id": str(log.actor_user_id) if log.actor_user_id else None,
                "recovery_case_id": str(log.recovery_case_id) if log.recovery_case_id else None,
                "metadata": log.metadata,
                "created_at": log.created_at.isoformat() if log.created_at else None,
            }
            for log in logs
        ]

    def get_timeline(self, case_id: UUID, limit: int = 100) -> list[dict]:
        """Get timeline gabungan: event, message, action, audit."""
        items = []

        # Funnel events
        events = self.db.query(FunnelEvent).filter(
            FunnelEvent.applicant_id.in_(
                self.db.query(RecoveryCase.applicant_id).filter(RecoveryCase.id == case_id)
            )
        ).order_by(FunnelEvent.event_at).all()

        for e in events:
            items.append({
                "type": "funnel_event",
                "timestamp": e.event_at.isoformat() if e.event_at else None,
                "event_name": e.event_name,
                "source": e.source,
                "metadata": e.metadata,
            })

        # Recovery actions
        actions = self.db.query(RecoveryAction).filter(
            RecoveryAction.recovery_case_id == case_id
        ).order_by(RecoveryAction.created_at).all()

        for a in actions:
            items.append({
                "type": "recovery_action",
                "timestamp": a.created_at.isoformat() if a.created_at else None,
                "action_type": a.action_type,
                "from_state": a.from_state,
                "to_state": a.to_state,
                "note": a.note,
                "metadata": a.metadata,
            })

        # WhatsApp messages
        messages = self.db.query(WhatsAppMessage).join(
            WhatsAppMessage.conversation
        ).filter(
            WhatsAppConversation.recovery_case_id == case_id
        ).order_by(WhatsAppMessage.sent_at).all()

        for m in messages:
            items.append({
                "type": "whatsapp_message",
                "timestamp": m.sent_at.isoformat() if m.sent_at else None,
                "direction": m.direction,
                "sender_type": m.sender_type,
                "message_type": m.message_type,
                "content": m.content,
                "action_key": m.action_key,
                "template_key": m.template_key,
            })

        # Audit logs
        audits = self.db.query(AuditLog).filter(
            AuditLog.recovery_case_id == case_id
        ).order_by(AuditLog.created_at).all()

        for a in audits:
            items.append({
                "type": "audit_log",
                "timestamp": a.created_at.isoformat() if a.created_at else None,
                "action": a.action,
                "from_state": a.from_state,
                "to_state": a.to_state,
                "metadata": a.metadata,
            })

        # Sort by timestamp
        items.sort(key=lambda x: x["timestamp"] or "")
        return items[:limit]