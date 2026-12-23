"""Model SQLAlchemy untuk database PostgreSQL."""
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """Aktor prototype: pendaftar, staf CS/KYC, admin/marketing."""
    __tablename__ = "users"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    role = Column(String(32), nullable=False)
    status = Column(String(16), nullable=False, default="active")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    __table_args__ = (
        CheckConstraint(
            "role IN ('investment_user', 'cs_kyc_staff', 'admin_marketing')",
            name="ck_users_role",
        ),
        CheckConstraint(
            "status IN ('active', 'inactive')",
            name="ck_users_status",
        ),
    )


class Applicant(Base):
    """Pendaftar utama."""
    __tablename__ = "applicants"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), unique=True, nullable=True)
    external_ref = Column(String(64), unique=True, nullable=False)
    first_name = Column(String(80), nullable=False)
    phone_masked = Column(String(32), nullable=True)
    cohort_label = Column(String(32), nullable=False, default="simulation")
    status = Column(String(40), nullable=False)
    device_ref = Column(String(80), nullable=True)
    is_simulation = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    __table_args__ = (
        CheckConstraint(
            "status IN ('installed', 'homepage_viewed', 'kyc_started', 'kyc_stuck', "
            "'kyc_rejected', 'kyc_resubmitted', 'kyc_approved', 'funding_started', "
            "'first_transaction_pending', 'first_transaction_completed', 'resolved', 'opted_out')",
            name="ck_applicants_status",
        ),
        Index("idx_applicants_status", "status"),
        Index("idx_applicants_cohort", "cohort_label"),
    )

    # Relationships
    user = relationship("User")
    kyc_submissions = relationship("KycSubmission", back_populates="applicant", order_by="KycSubmission.created_at.desc()")
    funnel_events = relationship("FunnelEvent", back_populates="applicant")
    recovery_cases = relationship("RecoveryCase", back_populates="applicant")
    conversations = relationship("WhatsAppConversation", back_populates="applicant")
    consents = relationship("Consent", back_populates="applicant")
    fraud_checks = relationship("FraudCheck", back_populates="applicant")


class KycSubmission(Base):
    """Attempt KYC atau resubmission."""
    __tablename__ = "kyc_submissions"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    applicant_id = Column(PG_UUID(as_uuid=True), ForeignKey("applicants.id", ondelete="CASCADE"), nullable=False)
    attempt_no = Column(Integer, nullable=False)
    status = Column(String(24), nullable=False)
    reason_code = Column(String(48), nullable=True)
    document_type = Column(String(24), nullable=True)
    file_ref = Column(String(255), nullable=True)
    validation_summary = Column(JSON, nullable=False, default={})
    submitted_at = Column(DateTime(timezone=True), nullable=True)
    validated_at = Column(DateTime(timezone=True), nullable=True)
    is_simulation = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    __table_args__ = (
        CheckConstraint("attempt_no >= 1", name="ck_kyc_submissions_attempt_no"),
        CheckConstraint(
            "status IN ('started', 'submitted', 'approved', 'rejected', 'needs_review')",
            name="ck_kyc_submissions_status",
        ),
        CheckConstraint(
            "reason_code IS NULL OR reason_code IN ('KTP_BLURRY', 'SELFIE_BLURRY', 'NPWP_MISMATCH', "
            "'BANK_INFO_MISMATCH', 'KYC_STUCK', 'APPROVED_NO_FUNDING', 'FUNDED_NO_FIRST_TRANSACTION')",
            name="ck_kyc_submissions_reason_code",
        ),
        CheckConstraint(
            "document_type IN ('ktp', 'selfie', 'npwp', 'bank_info', 'combined')",
            name="ck_kyc_submissions_document_type",
        ),
        UniqueConstraint("applicant_id", "attempt_no", name="uq_kyc_submissions_applicant_attempt"),
        Index("idx_kyc_submissions_applicant", "applicant_id", "created_at"),
        Index("idx_kyc_submissions_reason", "reason_code"),
    )

    applicant = relationship("Applicant", back_populates="kyc_submissions")
    fraud_checks = relationship("FraudCheck", back_populates="kyc_submission")


class FunnelEvent(Base):
    """Event funnel untuk metrik."""
    __tablename__ = "funnel_events"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    applicant_id = Column(PG_UUID(as_uuid=True), ForeignKey("applicants.id", ondelete="CASCADE"), nullable=False)
    event_name = Column(String(48), nullable=False)
    event_at = Column(DateTime(timezone=True), nullable=False)
    source = Column(String(48), nullable=False)
    metadata = Column(JSON, nullable=False, default={})
    cohort_label = Column(String(32), nullable=False, default="simulation")
    idempotency_key = Column(String(120), unique=True, nullable=False)
    is_simulation = Column(Boolean, nullable=False, default=True)

    __table_args__ = (
        CheckConstraint(
            "event_name IN ('install', 'homepage_viewed', 'kyc_started', 'kyc_step_completed', "
            "'kyc_completed', 'kyc_rejected', 'kyc_resubmitted', 'kyc_approved', "
            "'recovery_started', 'funding_started', 'funding_completed', "
            "'first_transaction_pending', 'first_transaction_completed', "
            "'human_review_started', 'recovery_resolved', 'opted_out')",
            name="ck_funnel_events_event_name",
        ),
        CheckConstraint(
            "source IN ('seed', 'simulator', 'api', 'staff')",
            name="ck_funnel_events_source",
        ),
        Index("idx_funnel_events_name_time", "event_name", "event_at"),
        Index("idx_funnel_events_applicant_time", "applicant_id", "event_at"),
    )

    applicant = relationship("Applicant", back_populates="funnel_events")


class RecoveryCase(Base):
    """State machine recovery case."""
    __tablename__ = "recovery_cases"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    case_ref = Column(String(32), unique=True, nullable=False)
    applicant_id = Column(PG_UUID(as_uuid=True), ForeignKey("applicants.id", ondelete="CASCADE"), nullable=False)
    kyc_submission_id = Column(PG_UUID(as_uuid=True), ForeignKey("kyc_submissions.id", ondelete="SET NULL"), nullable=True)
    reason_code = Column(String(48), nullable=False)
    state = Column(String(40), nullable=False)
    priority = Column(String(8), nullable=False, default="P3")
    next_action = Column(String(64), nullable=True)
    recovery_score = Column(Integer, nullable=True)
    fraud_risk = Column(String(8), nullable=True)
    assigned_to_user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    retry_count = Column(Integer, nullable=False, default=0)
    opened_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    is_simulation = Column(Boolean, nullable=False, default=True)

    __table_args__ = (
        CheckConstraint("case_ref ~ '^CASE-[0-9]{3,}$'", name="ck_recovery_cases_case_ref"),
        CheckConstraint(
            "reason_code IN ('KTP_BLURRY', 'SELFIE_BLURRY', 'NPWP_MISMATCH', "
            "'BANK_INFO_MISMATCH', 'KYC_STUCK', 'APPROVED_NO_FUNDING', 'FUNDED_NO_FIRST_TRANSACTION')",
            name="ck_recovery_cases_reason_code",
        ),
        CheckConstraint(
            "state IN ('detected', 'agent_contacted', 'guided_resubmission', 'awaiting_resubmission', "
            "'revalidation_pending', 'funding_guidance', 'first_transaction_pending', "
            "'human_review', 'resolved', 'opted_out')",
            name="ck_recovery_cases_state",
        ),
        CheckConstraint("priority IN ('P0', 'P1', 'P2', 'P3')", name="ck_recovery_cases_priority"),
        CheckConstraint(
            "next_action IS NULL OR next_action IN ('resubmit_document', 'funding_guidance', "
            "'first_transaction_guidance', 'needs_human_review', 'request_human', 'opt_out', 'validate_resubmission')",
            name="ck_recovery_cases_next_action",
        ),
        CheckConstraint("recovery_score BETWEEN 0 AND 100", name="ck_recovery_cases_score"),
        CheckConstraint("fraud_risk IN ('low', 'medium', 'high')", name="ck_recovery_cases_fraud_risk"),
        CheckConstraint("retry_count >= 0", name="ck_recovery_cases_retry"),
        Index("idx_recovery_cases_queue", "state", "priority", "opened_at"),
        Index("idx_recovery_cases_applicant", "applicant_id", "opened_at"),
    )

    applicant = relationship("Applicant", back_populates="recovery_cases")
    kyc_submission = relationship("KycSubmission")
    assigned_to = relationship("User")
    fraud_checks = relationship("FraudCheck", back_populates="recovery_case")
    conversations = relationship("WhatsAppConversation", back_populates="recovery_case")
    actions = relationship("RecoveryAction", back_populates="recovery_case")
    audit_logs = relationship("AuditLog", back_populates="recovery_case")


class WhatsAppConversation(Base):
    """Percakapan simulator."""
    __tablename__ = "whatsapp_conversations"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    applicant_id = Column(PG_UUID(as_uuid=True), ForeignKey("applicants.id", ondelete="CASCADE"), nullable=False)
    recovery_case_id = Column(PG_UUID(as_uuid=True), ForeignKey("recovery_cases.id", ondelete="SET NULL"), nullable=True)
    channel = Column(String(32), nullable=False, default="whatsapp_simulator")
    status = Column(String(16), nullable=False, default="open")
    started_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    closed_at = Column(DateTime(timezone=True), nullable=True)
    is_simulation = Column(Boolean, nullable=False, default=True)

    __table_args__ = (
        CheckConstraint(
            "channel IN ('whatsapp_simulator', 'whatsapp_business_assumption')",
            name="ck_conversations_channel",
        ),
        CheckConstraint(
            "status IN ('open', 'paused', 'closed', 'opted_out')",
            name="ck_conversations_status",
        ),
        Index("idx_conversations_applicant", "applicant_id", "started_at"),
    )

    applicant = relationship("Applicant", back_populates="conversations")
    recovery_case = relationship("RecoveryCase", back_populates="conversations")
    messages = relationship("WhatsAppMessage", back_populates="conversation", order_by="WhatsAppMessage.sent_at")


class WhatsAppMessage(Base):
    """Pesan masuk/keluar simulator."""
    __tablename__ = "whatsapp_messages"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    conversation_id = Column(PG_UUID(as_uuid=True), ForeignKey("whatsapp_conversations.id", ondelete="CASCADE"), nullable=False)
    applicant_id = Column(PG_UUID(as_uuid=True), ForeignKey("applicants.id", ondelete="CASCADE"), nullable=False)
    direction = Column(String(8), nullable=False)
    sender_type = Column(String(16), nullable=False)
    message_type = Column(String(24), nullable=False)
    content = Column(Text, nullable=False)
    action_key = Column(String(48), nullable=True)
    template_key = Column(String(64), nullable=True)
    delivery_status = Column(String(16), nullable=False, default="simulated")
    idempotency_key = Column(String(120), unique=True, nullable=True)
    sent_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    is_simulation = Column(Boolean, nullable=False, default=True)

    __table_args__ = (
        CheckConstraint("direction IN ('inbound', 'outbound')", name="ck_messages_direction"),
        CheckConstraint(
            "sender_type IN ('applicant', 'agent', 'staff', 'system')",
            name="ck_messages_sender_type",
        ),
        CheckConstraint(
            "message_type IN ('text', 'button', 'document_ref', 'system_event')",
            name="ck_messages_message_type",
        ),
        CheckConstraint(
            "delivery_status IN ('queued', 'sent', 'delivered', 'failed', 'simulated')",
            name="ck_messages_delivery_status",
        ),
        Index("idx_messages_conversation_time", "conversation_id", "sent_at"),
    )

    conversation = relationship("WhatsAppConversation", back_populates="messages")
    applicant = relationship("Applicant")


class Consent(Base):
    """Status consent simulasi."""
    __tablename__ = "consents"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    applicant_id = Column(PG_UUID(as_uuid=True), ForeignKey("applicants.id", ondelete="CASCADE"), nullable=False)
    consent_type = Column(String(32), nullable=False)
    status = Column(String(16), nullable=False)
    source = Column(String(32), nullable=False)
    recorded_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    metadata = Column(JSON, nullable=False, default={})
    is_simulation = Column(Boolean, nullable=False, default=True)

    __table_args__ = (
        CheckConstraint(
            "consent_type IN ('recovery_message', 'whatsapp_contact', 'data_processing_simulation')",
            name="ck_consents_consent_type",
        ),
        CheckConstraint(
            "status IN ('opt_in', 'opt_out', 'unknown')",
            name="ck_consents_status",
        ),
        CheckConstraint(
            "source IN ('simulator', 'seed', 'staff', 'api')",
            name="ck_consents_source",
        ),
        UniqueConstraint("applicant_id", "consent_type", name="uq_consents_applicant_type"),
    )

    applicant = relationship("Applicant", back_populates="consents")


class FraudCheck(Base):
    """Assessment FraudShield."""
    __tablename__ = "fraud_checks"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    applicant_id = Column(PG_UUID(as_uuid=True), ForeignKey("applicants.id", ondelete="CASCADE"), nullable=False)
    recovery_case_id = Column(PG_UUID(as_uuid=True), ForeignKey("recovery_cases.id", ondelete="SET NULL"), nullable=True)
    kyc_submission_id = Column(PG_UUID(as_uuid=True), ForeignKey("kyc_submissions.id", ondelete="SET NULL"), nullable=True)
    classification = Column(String(48), nullable=False)
    fraud_trigger_code = Column(String(64), nullable=True)
    fraud_risk = Column(String(8), nullable=False)
    next_action = Column(String(64), nullable=False)
    signals = Column(JSON, nullable=False, default=[])
    rule_version = Column(String(32), nullable=False)
    model_name = Column(String(80), nullable=True)
    model_version = Column(String(32), nullable=True)
    feature_version = Column(String(32), nullable=True)
    checked_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    is_simulation = Column(Boolean, nullable=False, default=True)

    __table_args__ = (
        CheckConstraint(
            "classification IN ('correctable_data_issue', 'possible_identity_fraud_indicator', 'needs_more_information')",
            name="ck_fraud_checks_classification",
        ),
        CheckConstraint(
            "fraud_trigger_code IS NULL OR fraud_trigger_code IN ('IDENTITY_FIELDS_INCONSISTENT', "
            "'MANY_APPLICANTS_ONE_DEVICE', 'REPEATED_RESUBMISSION_FAILURE', "
            "'DOCUMENT_FIELDS_CHANGE_REPEATEDLY', 'KYC_RESULT_CONFLICT', 'UNUSUAL_RECOVERY_PATTERN')",
            name="ck_fraud_checks_trigger_code",
        ),
        CheckConstraint("fraud_risk IN ('low', 'medium', 'high')", name="ck_fraud_checks_fraud_risk"),
        CheckConstraint(
            "next_action IN ('automatic_recovery', 'needs_human_review', 'request_human')",
            name="ck_fraud_checks_next_action",
        ),
        Index("idx_fraud_checks_applicant_time", "applicant_id", "checked_at"),
        Index("idx_fraud_checks_risk", "fraud_risk", "checked_at"),
    )

    applicant = relationship("Applicant", back_populates="fraud_checks")
    recovery_case = relationship("RecoveryCase", back_populates="fraud_checks")
    kyc_submission = relationship("KycSubmission", back_populates="fraud_checks")


class RecoveryAction(Base):
    """Action terstruktur untuk audit trail."""
    __tablename__ = "recovery_actions"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    recovery_case_id = Column(PG_UUID(as_uuid=True), ForeignKey("recovery_cases.id", ondelete="CASCADE"), nullable=False)
    actor_user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action_type = Column(String(48), nullable=False)
    from_state = Column(String(40), nullable=True)
    to_state = Column(String(40), nullable=True)
    note = Column(Text, nullable=True)
    metadata = Column(JSON, nullable=False, default={})
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    is_simulation = Column(Boolean, nullable=False, default=True)

    __table_args__ = (
        CheckConstraint(
            "action_type IN ('start_recovery', 'send_agent_message', 'request_resubmission', "
            "'validate_resubmission', 'take_over', 'request_more_information', "
            "'resolve_case', 'opt_out')",
            name="ck_recovery_actions_action_type",
        ),
        Index("idx_recovery_actions_case_time", "recovery_case_id", "created_at"),
    )

    recovery_case = relationship("RecoveryCase", back_populates="actions")
    actor = relationship("User")


class AuditLog(Base):
    """Audit log untuk perubahan state dan aksi penting."""
    __tablename__ = "audit_logs"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    actor_user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    applicant_id = Column(PG_UUID(as_uuid=True), ForeignKey("applicants.id", ondelete="SET NULL"), nullable=True)
    recovery_case_id = Column(PG_UUID(as_uuid=True), ForeignKey("recovery_cases.id", ondelete="SET NULL"), nullable=True)
    action = Column(String(64), nullable=False)
    from_state = Column(String(40), nullable=True)
    to_state = Column(String(40), nullable=True)
    metadata = Column(JSON, nullable=False, default={})
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    is_simulation = Column(Boolean, nullable=False, default=True)

    __table_args__ = (
        Index("idx_audit_logs_case_time", "recovery_case_id", "created_at"),
        Index("idx_audit_logs_applicant_time", "applicant_id", "created_at"),
    )

    actor = relationship("User")
    applicant = relationship("Applicant")
    recovery_case = relationship("RecoveryCase", back_populates="audit_logs")