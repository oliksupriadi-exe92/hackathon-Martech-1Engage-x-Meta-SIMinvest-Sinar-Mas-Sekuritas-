"""Skema Pydantic untuk Applicant dan status KYC."""
from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SimulationBase(BaseModel):
    """Base model dengan flag simulasi."""
    model_config = ConfigDict(extra="forbid")
    is_simulation: bool = True


class ApplicantStatus(str, Enum):
    """Status applicant (kanonik dari API_DATABASE.md)."""
    INSTALLED = "installed"
    HOMEPAGE_VIEWED = "homepage_viewed"
    KYC_STARTED = "kyc_started"
    KYC_STUCK = "kyc_stuck"
    KYC_REJECTED = "kyc_rejected"
    KYC_APPROVED = "kyc_approved"
    FUNDING_STARTED = "funding_started"
    FIRST_TRANSACTION_PENDING = "first_transaction_pending"
    FIRST_TRANSACTION_COMPLETED = "first_transaction_completed"
    RESOLVED = "resolved"
    OPTED_OUT = "opted_out"


class ApplicantBase(SimulationBase):
    """Base applicant fields."""
    external_ref: str
    first_name: str
    phone_masked: str | None = None
    cohort_label: str = "simulation"
    status: ApplicantStatus
    device_ref: str | None = None


class ApplicantCreate(ApplicantBase):
    """Request untuk create applicant."""
    user_id: UUID | None = None


class ApplicantResponse(ApplicantBase):
    """Response applicant detail."""
    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: UUID
    user_id: UUID | None = None
    created_at: datetime
    updated_at: datetime


class ApplicantListItem(SimulationBase):
    """Item untuk list applicant dengan filter."""
    applicant_id: UUID
    case_id: UUID | None = None
    case_ref: str | None = None
    external_ref: str
    first_name: str
    status: ApplicantStatus
    reason_code: str | None = None
    recovery_state: str | None = None
    priority: str | None = Field(default=None, pattern=r"^P[0-3]$")
    fraud_risk: str | None = None
    consent_status: str | None = None


class ApplicantListResponse(SimulationBase):
    """Response paginated list applicant."""
    items: list[ApplicantListItem]
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=100)
    total: int = Field(ge=0)


class ApplicantFilterParams(BaseModel):
    """Parameter filter untuk GET /applicants."""
    status: ApplicantStatus | None = None
    reason_code: str | None = None
    priority: str | None = Field(default=None, pattern=r"^P[0-3]$")
    fraud_risk: str | None = None
    recovery_state: str | None = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)