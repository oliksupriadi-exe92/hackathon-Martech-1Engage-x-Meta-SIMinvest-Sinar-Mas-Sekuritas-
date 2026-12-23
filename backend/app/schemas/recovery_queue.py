"""Skema Pydantic untuk Recovery Queue dan staff action."""
from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SimulationBase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    is_simulation: bool = True


class EscalateRequest(SimulationBase):
    """Request eskalasi ke staf."""
    reason: str = Field(min_length=1, max_length=80)
    priority: str = Field(pattern=r"^P[0-3]$")
    note: str | None = Field(default=None, max_length=2000)
    requested_by: str = Field(pattern=r"^(agent|applicant|staff)$")
    idempotency_key: str = Field(min_length=1, max_length=120)


class EscalateResponse(SimulationBase):
    """Response eskalasi."""
    case_id: UUID
    state: str
    priority: str
    queue: str
    user_message_mode: str
    is_simulation: bool


class StaffDecisionRequest(SimulationBase):
    """Request keputusan staf."""
    staff_user_id: UUID
    decision: str = Field(pattern=r"^(request_more_information|allow_guided_recovery|resolve_no_recovery)$")
    note: str = Field(min_length=1, max_length=2000)
    idempotency_key: str = Field(min_length=1, max_length=120)


class StaffDecisionResponse(SimulationBase):
    """Response keputusan staf."""
    case_id: UUID
    decision: str
    case_state: str
    next_action: str
    audit_log_created: bool
    decided_at: datetime


class RecoveryQueueItem(SimulationBase):
    """Item untuk Recovery Queue."""
    case_id: UUID
    case_ref: str
    applicant_id: UUID
    external_ref: str
    first_name: str
    reason_code: str
    reason_internal: str | None = None
    fraud_risk: str
    priority: str
    state: str
    opened_at: datetime
    assigned_to: str | None = None


class RecoveryQueueResponse(SimulationBase):
    """Response Recovery Queue."""
    items: list[RecoveryQueueItem]
    total: int


class TakeOverRequest(SimulationBase):
    """Request ambil alih kasus oleh staf."""
    staff_user_id: UUID
    idempotency_key: str = Field(min_length=1, max_length=120)


class TakeOverResponse(SimulationBase):
    """Response ambil alih."""
    case_id: UUID
    assigned_to: UUID
    case_state: str