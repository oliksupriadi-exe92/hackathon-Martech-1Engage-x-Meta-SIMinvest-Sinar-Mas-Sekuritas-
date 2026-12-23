"""Skema Pydantic untuk Funnel Event."""
from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SimulationBase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    is_simulation: bool = True


class FunnelEventName(str, Enum):
    """Nama event funnel (kanonik)."""
    INSTALL = "install"
    HOMEPAGE_VIEWED = "homepage_viewed"
    KYC_STARTED = "kyc_started"
    KYC_STEP_COMPLETED = "kyc_step_completed"
    KYC_COMPLETED = "kyc_completed"
    KYC_REJECTED = "kyc_rejected"
    KYC_RESUBMITTED = "kyc_resubmitted"
    KYC_APPROVED = "kyc_approved"
    RECOVERY_STARTED = "recovery_started"
    FUNDING_STARTED = "funding_started"
    FUNDING_COMPLETED = "funding_completed"
    FIRST_TRANSACTION_PENDING = "first_transaction_pending"
    FIRST_TRANSACTION_COMPLETED = "first_transaction_completed"
    HUMAN_REVIEW_STARTED = "human_review_started"
    RECOVERY_RESOLVED = "recovery_resolved"
    OPTED_OUT = "opted_out"


class FunnelEventSource(str, Enum):
    """Sumber event funnel."""
    SEED = "seed"
    SIMULATOR = "simulator"
    API = "api"
    STAFF = "staff"


class FunnelEventCreate(SimulationBase):
    """Request untuk create funnel event."""
    applicant_id: UUID
    event_name: FunnelEventName
    event_at: datetime
    source: FunnelEventSource
    metadata: dict = Field(default_factory=dict)
    cohort_label: str = "simulation"
    idempotency_key: str = Field(min_length=1, max_length=120)


class FunnelEventResponse(SimulationBase):
    """Response funnel event."""
    id: UUID
    applicant_id: UUID
    event_name: FunnelEventName
    event_at: datetime
    source: FunnelEventSource
    metadata: dict
    cohort_label: str
    idempotency_key: str
    is_simulation: bool
    created_at: datetime