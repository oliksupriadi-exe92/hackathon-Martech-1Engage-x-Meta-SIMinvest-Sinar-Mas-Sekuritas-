"""API Routes untuk Dashboard dan Impact Report."""
from uuid import UUID
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db_session, get_role_context, RoleContext
from app.schemas.dashboard import (
    FunnelMetricsResponse, RecoveryQueueSummary, RecoveryStatusSummary,
    ImpactReportResponse
)
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboard"])


@router.get("/funnel", response_model=FunnelMetricsResponse)
def get_dashboard_funnel_metrics(
    db: Session = Depends(get_db_session),
    current_user: RoleContext = Depends(get_role_context),
):
    """
    Get funnel metrics untuk dashboard.
    Access: admin_marketing, cs_kyc_staff.
    """
    if current_user.role not in ("admin_marketing", "cs_kyc_staff"):
        raise HTTPException(status_code=403, detail="Akses ditolak: butuh role admin_marketing atau cs_kyc_staff")

    service = DashboardService(db)
    return service.get_funnel_metrics()


@router.get("/recovery-queue", response_model=RecoveryQueueSummary)
def get_recovery_queue_summary(
    db: Session = Depends(get_db_session),
    current_user: RoleContext = Depends(get_role_context),
    state: Optional[str] = Query(None, description="Filter by state"),
    priority: Optional[str] = Query(None, description="Filter by priority"),
):
    """
    Get recovery queue summary untuk CS/KYC staff.
    Access: cs_kyc_staff, admin_marketing.
    """
    if current_user.role not in ("cs_kyc_staff", "admin_marketing"):
        raise HTTPException(status_code=403, detail="Akses ditolak: butuh role cs_kyc_staff atau admin_marketing")

    service = DashboardService(db)
    return service.get_recovery_queue_summary(state=state, priority=priority)


@router.get("/recovery-status", response_model=RecoveryStatusSummary)
def get_recovery_status_summary(
    db: Session = Depends(get_db_session),
    current_user: RoleContext = Depends(get_role_context),
):
    """
    Get recovery status summary untuk dashboard.
    Access: admin_marketing, cs_kyc_staff.
    """
    if current_user.role not in ("admin_marketing", "cs_kyc_staff"):
        raise HTTPException(status_code=403, detail="Akses ditolak: butuh role admin_marketing atau cs_kyc_staff")

    service = DashboardService(db)
    return service.get_recovery_status_summary()


@router.get("/impact-report", response_model=ImpactReportResponse)
def get_impact_report(
    db: Session = Depends(get_db_session),
    current_user: RoleContext = Depends(get_role_context),
):
    """
    Get impact report untuk admin marketing.
    Access: admin_marketing only.
    """
    if current_user.role != "admin_marketing":
        raise HTTPException(status_code=403, detail="Akses ditolak: butuh role admin_marketing")

    service = DashboardService(db)
    return service.get_impact_report()