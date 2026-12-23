"""Applicant Service - query pendaftar dengan filter."""
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.db.models import Applicant, RecoveryCase, Consent, FraudCheck
from app.schemas.applicant import ApplicantFilterParams, ApplicantListItem, ApplicantStatus


class ApplicantService:
    """Service untuk query daftar dan detail applicant."""

    def __init__(self, db: Session):
        self.db = db

    def get_applicants(self, params: ApplicantFilterParams) -> tuple[list[ApplicantListItem], int]:
        """
        Get daftar applicant dengan filter dan pagination.
        Return (items, total_count).
        """
        query = self.db.query(
            Applicant,
            RecoveryCase.id.label("case_id"),
            RecoveryCase.case_ref,
            RecoveryCase.state.label("recovery_state"),
            RecoveryCase.priority,
            RecoveryCase.recovery_score,
            RecoveryCase.fraud_risk,
            RecoveryCase.reason_code,
        ).outerjoin(
            RecoveryCase, RecoveryCase.applicant_id == Applicant.id
        ).filter(Applicant.is_simulation == True)

        # Apply filters
        if params.status:
            query = query.filter(Applicant.status == params.status.value)
        if params.reason_code:
            query = query.filter(RecoveryCase.reason_code == params.reason_code)
        if params.priority:
            query = query.filter(RecoveryCase.priority == params.priority)
        if params.fraud_risk:
            query = query.filter(RecoveryCase.fraud_risk == params.fraud_risk)
        if params.recovery_state:
            query = query.filter(RecoveryCase.state == params.recovery_state)

        # Total count
        total = query.count()

        # Pagination
        offset = (params.page - 1) * params.page_size
        results = query.order_by(Applicant.created_at.desc()).offset(offset).limit(params.page_size).all()

        # Get consent status for each applicant
        applicant_ids = [r.Applicant.id for r in results]
        consents = {}
        if applicant_ids:
            consent_results = self.db.query(Consent).filter(
                Consent.applicant_id.in_(applicant_ids),
                Consent.consent_type == "recovery_message"
            ).all()
            consents = {c.applicant_id: c.status for c in consent_results}

        # Build items
        items = []
        for row in results:
            app = row.Applicant
            items.append(ApplicantListItem(
                applicant_id=app.id,
                case_id=row.case_id,
                case_ref=row.case_ref,
                external_ref=app.external_ref,
                first_name=app.first_name,
                status=ApplicantStatus(app.status),
                reason_code=row.reason_code,
                recovery_state=row.recovery_state,
                priority=row.priority,
                fraud_risk=row.fraud_risk,
                consent_status=consents.get(app.id),
                is_simulation=True,
            ))

        return items, total

    def get_applicant_detail(self, applicant_id: UUID) -> Applicant | None:
        """Get detail applicant dengan relasi."""
        return self.db.query(Applicant).options(
            joinedload(Applicant.kyc_submissions),
            joinedload(Applicant.recovery_cases),
            joinedload(Applicant.conversations).joinedload(WhatsAppConversation.messages),
        ).filter(Applicant.id == applicant_id).first()