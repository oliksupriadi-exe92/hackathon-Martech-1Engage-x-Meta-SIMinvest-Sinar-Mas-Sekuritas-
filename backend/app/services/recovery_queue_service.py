"""Recovery Queue Service - antrean human_review dan aksi staf."""
from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.db.models import RecoveryCase, RecoveryAction, AuditLog, User, Applicant
from app.schemas.recovery import RecoveryState
from app.schemas.recovery_queue import EscalateRequest, StaffDecisionRequest, TakeOverRequest


class RecoveryQueueService:
    """Service untuk Recovery Queue dan aksi staf."""

    def __init__(self, db: Session):
        self.db = db

    def escalate_case(
        self,
        case_id: UUID,
        request: EscalateRequest,
    ) -> RecoveryCase:
        """Eskalasi case ke staf (state -> human_review)."""
        case = self.db.query(RecoveryCase).filter(RecoveryCase.id == case_id).first()
        if not case:
            raise ValueError("Case tidak ditemukan")

        from_state = case.state
        case.state = RecoveryState.HUMAN_REVIEW.value
        case.priority = request.priority
        case.next_action = "needs_human_review"
        case.assigned_to_user_id = None

        # Recovery action
        action = RecoveryAction(
            recovery_case_id=case.id,
            action_type="start_recovery",
            from_state=from_state,
            to_state=RecoveryState.HUMAN_REVIEW.value,
            note=request.note,
            metadata={
                "reason": request.reason,
                "requested_by": request.requested_by,
                "idempotency_key": request.idempotency_key,
            },
        )
        self.db.add(action)

        # Audit log
        audit = AuditLog(
            recovery_case_id=case.id,
            applicant_id=case.applicant_id,
            action="escalate",
            from_state=from_state,
            to_state=RecoveryState.HUMAN_REVIEW.value,
            metadata={
                "reason": request.reason,
                "priority": request.priority,
                "requested_by": request.requested_by,
            },
        )
        self.db.add(audit)

        self.db.flush()
        return case

    def take_over(self, case_id: UUID, request: TakeOverRequest) -> RecoveryCase:
        """Staf mengambil alih case."""
        case = self.db.query(RecoveryCase).filter(RecoveryCase.id == case_id).first()
        if not case:
            raise ValueError("Case tidak ditemukan")

        staff = self.db.query(User).filter(User.id == request.staff_user_id).first()
        if not staff or staff.role != "cs_kyc_staff":
            raise ValueError("Staff tidak valid")

        from_state = case.state
        case.assigned_to_user_id = request.staff_user_id

        action = RecoveryAction(
            recovery_case_id=case.id,
            actor_user_id=request.staff_user_id,
            action_type="take_over",
            from_state=from_state,
            to_state=case.state,
            metadata={"idempotency_key": request.idempotency_key},
        )
        self.db.add(action)

        audit = AuditLog(
            recovery_case_id=case.id,
            actor_user_id=request.staff_user_id,
            applicant_id=case.applicant_id,
            action="take_over",
            from_state=from_state,
            to_state=case.state,
            metadata={"staff_id": str(request.staff_user_id)},
        )
        self.db.add(audit)

        self.db.flush()
        return case

    def staff_decision(
        self,
        case_id: UUID,
        request: StaffDecisionRequest,
    ) -> RecoveryCase:
        """Staf membuat keputusan pada case human_review."""
        case = self.db.query(RecoveryCase).filter(RecoveryCase.id == case_id).first()
        if not case:
            raise ValueError("Case tidak ditemukan")

        if case.state != RecoveryState.HUMAN_REVIEW.value:
            raise ValueError("Keputusan staf hanya untuk case human_review")

        staff = self.db.query(User).filter(User.id == request.staff_user_id).first()
        if not staff or staff.role not in ("cs_kyc_staff", "admin_marketing"):
            raise ValueError("Staff tidak valid")

        from_state = case.state
        next_action_map = {
            "request_more_information": "needs_human_review",
            "allow_guided_recovery": "resubmit_document",
            "resolve_no_recovery": "opt_out",
        }
        to_state_map = {
            "request_more_information": RecoveryState.HUMAN_REVIEW.value,
            "allow_guided_recovery": RecoveryState.GUIDED_RESUBMISSION.value,
            "resolve_no_recovery": RecoveryState.RESOLVED.value,
        }

        case.next_action = next_action_map[request.decision]
        case.state = to_state_map[request.decision]

        if request.decision == "resolve_no_recovery":
            case.resolved_at = datetime.now(timezone.utc)

        action = RecoveryAction(
            recovery_case_id=case.id,
            actor_user_id=request.staff_user_id,
            action_type="resolve_case" if request.decision == "resolve_no_recovery" else "request_more_information",
            from_state=from_state,
            to_state=case.state,
            note=request.note,
            metadata={
                "decision": request.decision,
                "idempotency_key": request.idempotency_key,
            },
        )
        self.db.add(action)

        audit = AuditLog(
            recovery_case_id=case.id,
            actor_user_id=request.staff_user_id,
            applicant_id=case.applicant_id,
            action="staff_decision",
            from_state=from_state,
            to_state=case.state,
            metadata={"decision": request.decision, "note": request.note},
        )
        self.db.add(audit)

        self.db.flush()
        return case

    def get_queue(
        self,
        state: str | None = None,
        priority: str | None = None,
        reason_code: str | None = None,
        fraud_risk: str | None = None,
        unassigned_only: bool = False,
    ) -> list[RecoveryCase]:
        """Get recovery queue dengan filter."""
        query = self.db.query(RecoveryCase).filter(
            RecoveryCase.state == RecoveryState.HUMAN_REVIEW.value,
            RecoveryCase.is_simulation == True,
        )

        if state:
            query = query.filter(RecoveryCase.state == state)
        if priority:
            query = query.filter(RecoveryCase.priority == priority)
        if reason_code:
            query = query.filter(RecoveryCase.reason_code == reason_code)
        if fraud_risk:
            query = query.filter(RecoveryCase.fraud_risk == fraud_risk)
        if unassigned_only:
            query = query.filter(RecoveryCase.assigned_to_user_id == None)

        return query.order_by(RecoveryCase.priority, RecoveryCase.opened_at).all()