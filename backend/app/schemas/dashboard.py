"""Skema Pydantic untuk Dashboard Funnel dan Laporan Dampak."""
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SimulationBase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    is_simulation: bool = True


class FunnelStage(BaseModel):
    """Satu tahap funnel."""
    name: str
    count: int | None = Field(default=None, ge=0)
    value_state: str = Field(pattern=r"^(available|unavailable)$")
    denominator: int | None = Field(default=None, ge=0)
    rate: float | None = Field(default=None, ge=0, le=1)


class FunnelMetricsResponse(SimulationBase):
    """Response metrik funnel."""
    cohort: str
    stages: list[FunnelStage]
    definitions: dict[str, str]


class ImpactMetric(BaseModel):
    """Metrik dampak dengan numerator/denominator."""
    numerator: int | None = Field(default=None, ge=0)
    denominator: int | None = Field(default=None, ge=0)
    value: float | int | None = None
    value_idr: int | None = Field(default=None, ge=0)
    label: str


class ImpactReportResponse(SimulationBase):
    """Response laporan dampak."""
    cohort: str
    period: dict[str, str]
    metrics: dict[str, ImpactMetric]
    warning: str


class RecoveryQueueSummary(SimulationBase):
    """Ringkasan Recovery Queue untuk dashboard."""
    P0: int = 0
    P1: int = 0
    P2: int = 0
    P3: int = 0
    total: int = 0


class RecoveryStatusSummary(SimulationBase):
    """Ringkasan status recovery untuk dashboard."""
    ktp_blurry: int = 0
    npwp_mismatch: int = 0
    approved_no_funding: int = 0
    human_review: int = 0
    total_cases: int = 0