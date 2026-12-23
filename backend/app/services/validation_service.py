"""Validation Service - validasi ulang KYC simulasi."""
from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.db.models import KycSubmission, Applicant, FunnelEvent, RecoveryCase, RecoveryAction, AuditLog
from app.schemas.funnel import FunnelEventCreate, FunnelEventName, FunnelEventSource
from app.schemas.kyc import ReasonCode
from app.schemas.recovery import RecoveryState
from app.services.funnel_event_service import FunnelEventService


class ValidationService:
    """Service untuk validasi ulang KYC submission simulasi."""

    def __init__(self, db: Session):
        self.db = db
        self.funnel_service = FunnelEventService(db)

    def validate_submission(
        self,
        submission_id: UUID,
        validation_result: str,  # "passed" | "failed" | "needs_review"
        validation_summary: dict,
        validated_by: str = "simulation_engine",
    ) -> tuple[KycSubmission, list[str]]:
        """
        Validasi submission KYC.
        Return (updated_submission, funnel_events_created).
        """
        submission = self.db.query(KycSubmission).filter(KycSubmission.id == submission_id).first()
        if not submission:
            raise ValueError("Submission tidak ditemukan")

        # Update submission
        # Map validation_result to allowed status values
        status_map = {"passed": "approved", "failed": "rejected", "needs_review": "needs_review"}
        submission.status = status_map.get(validation_result, validation_result)
        submission.validation_summary = validation_summary
        submission.validated_at = datetime.now(timezone.utc)

        events_created = []

        if validation_result == "passed":
            # Update applicant status ke kyc_approved
            applicant = self.db.query(Applicant).filter(Applicant.id == submission.applicant_id).first()
            if applicant:
                applicant.status = "kyc_approved"
                applicant.updated_at = datetime.now(timezone.utc)

            # Record funnel events
            events_created.append(self.funnel_service.record_event(
                # kyc_resubmitted
                FunnelEventCreate(
                    applicant_id=submission.applicant_id,
                    event_name="kyc_resubmitted",
                    event_at=datetime.now(timezone.utc),
                    source="simulator",
                    metadata={"attempt_no": submission.attempt_no},
                    idempotency_key=f"kyc-resubmitted-{submission_id}",
                )
            ).event_name)

            events_created.append(self.funnel_service.record_event(
                # kyc_approved
                FunnelEventCreate(
                    applicant_id=submission.applicant_id,
                    event_name="kyc_approved",
                    event_at=datetime.now(timezone.utc),
                    source="simulator",
                    metadata={"source": "recovery_validation"},
                    idempotency_key=f"kyc-approved-recovery-{submission_id}",
                )
            ).event_name)

            # Update recovery case jika ada
            recovery_case = self.db.query(RecoveryCase).filter(
                RecoveryCase.kyc_submission_id == submission_id
            ).first()
            if recovery_case:
                recovery_case.state = RecoveryState.FUNDING_GUIDANCE.value
                recovery_case.next_action = "funding_guidance"
                recovery_case.resolved_at = None
                recovery_case.updated_at = datetime.now(timezone.utc)

                # Record recovery action
                action = RecoveryAction(
                    recovery_case_id=recovery_case.id,
                    action_type="validate_resubmission",
                    from_state=RecoveryState.REVALIDATION_PENDING.value,
                    to_state=RecoveryState.FUNDING_GUIDANCE.value,
                    metadata={"submission_id": str(submission_id), "result": "passed"},
                )
                self.db.add(action)

                # Audit log
                audit = AuditLog(
                    recovery_case_id=recovery_case.id,
                    applicant_id=submission.applicant_id,
                    action="validate_resubmission",
                    from_state=RecoveryState.REVALIDATION_PENDING.value,
                    to_state=RecoveryState.FUNDING_GUIDANCE.value,
                    metadata={"submission_id": str(submission_id), "result": "passed"},
                )
                self.db.add(audit)

        elif validation_result == "failed":
            # Stay in revalidation_pending or go back to guided_resubmission
            recovery_case = self.db.query(RecoveryCase).filter(
                RecoveryCase.kyc_submission_id == submission_id
            ).first()
            if recovery_case:
                recovery_case.state = RecoveryState.GUIDED_RESUBMISSION.value
                recovery_case.next_action = "resubmit_document"
                recovery_case.retry_count += 1

                action = RecoveryAction(
                    recovery_case_id=recovery_case.id,
                    action_type="validate_resubmission",
                    from_state=RecoveryState.REVALIDATION_PENDING.value,
                    to_state=RecoveryState.GUIDED_RESUBMISSION.value,
                    metadata={"submission_id": str(submission_id), "result": "failed"},
                )
                self.db.add(action)

        self.db.flush()
        return submission, events_created