"""Dependencies untuk FastAPI: DB session dan role context."""
from typing import Generator, Optional
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.db.models import User, Applicant

settings = get_settings()


def get_db_session() -> Generator[Session, None, None]:
    """Dependency untuk mendapatkan session database."""
    yield from get_db()


# Role dummy untuk prototype
VALID_ROLES = {"investment_user", "cs_kyc_staff", "admin_marketing"}


class RoleContext:
    """Context role untuk request."""

    def __init__(
        self,
        role: str,
        user_id: Optional[UUID] = None,
        applicant_id: Optional[UUID] = None,
    ):
        if role not in VALID_ROLES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Role tidak valid: {role}. Harus salah satu: {VALID_ROLES}",
            )
        self.role = role
        self.user_id = user_id
        self.applicant_id = applicant_id

    def is_staff(self) -> bool:
        return self.role in {"cs_kyc_staff", "admin_marketing"}

    def is_admin(self) -> bool:
        return self.role == "admin_marketing"

    def is_applicant(self) -> bool:
        return self.role == "investment_user"


def get_role_context(
    x_role: str = Header(..., alias="X-Role"),
    x_user_id: Optional[str] = Header(None, alias="X-User-ID"),
    x_applicant_id: Optional[str] = Header(None, alias="X-Applicant-ID"),
) -> RoleContext:
    """
    Dependency untuk mendapatkan role context dari header.

    Header:
    - X-Role: investment_user | cs_kyc_staff | admin_marketing (wajib)
    - X-User-ID: UUID user (opsional)
    - X-Applicant-ID: UUID applicant (opsional, untuk pendaftar)
    """
    user_id = UUID(x_user_id) if x_user_id else None
    applicant_id = UUID(x_applicant_id) if x_applicant_id else None
    return RoleContext(role=x_role, user_id=user_id, applicant_id=applicant_id)


def require_staff(role_ctx: RoleContext = Depends(get_role_context)) -> RoleContext:
    """Dependency yang memerlukan role staf atau admin."""
    if not role_ctx.is_staff():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Akses ditolak: memerlukan role staf CS/KYC atau admin",
        )
    return role_ctx


def require_admin(role_ctx: RoleContext = Depends(get_role_context)) -> RoleContext:
    """Dependency yang memerlukan role admin."""
    if not role_ctx.is_admin():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Akses ditolak: memerlukan role admin/marketing",
        )
    return role_ctx


def get_current_applicant(
    role_ctx: RoleContext = Depends(get_role_context),
    db: Session = Depends(get_db_session),
) -> Applicant:
    """Get applicant untuk role investment_user."""
    if not role_ctx.is_applicant():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Endpoint ini hanya untuk pendaftar",
        )
    if not role_ctx.applicant_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Header X-Applicant-ID wajib untuk role investment_user",
        )
    applicant = db.query(Applicant).filter(Applicant.id == role_ctx.applicant_id).first()
    if not applicant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Applicant tidak ditemukan",
        )
    return applicant


def verify_applicant_ownership(
    applicant_id: UUID,
    role_ctx: RoleContext = Depends(get_role_context),
    db: Session = Depends(get_db_session),
) -> Applicant:
    """Verifikasi ownership applicant (pendaftar hanya bisa akses data sendiri, staf bisa akses semua)."""
    applicant = db.query(Applicant).filter(Applicant.id == applicant_id).first()
    if not applicant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Applicant tidak ditemukan",
        )
    if role_ctx.is_applicant() and role_ctx.applicant_id != applicant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tidak diizinkan mengakses data pendaftar lain",
        )
    return applicant