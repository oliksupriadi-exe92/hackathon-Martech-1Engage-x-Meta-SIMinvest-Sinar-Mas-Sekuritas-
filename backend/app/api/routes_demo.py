"""Endpoint untuk operasi demo (reset data demo ke kondisi seed awal)."""

from fastapi import APIRouter, Depends

from app.api.deps import require_admin
from app.demo_reset import reset_demo_data

router = APIRouter(prefix="/api/v1/demo", tags=["Demo"])


@router.post("/reset", status_code=200)
def reset_demo_data_endpoint(role_ctx=Depends(require_admin)):
    """Kembalikan semua data demo ke kondisi seed awal.

    Menjalankan migrasi skema, ulang seed.sql, lalu memulihkan state 4 case
    demo (CASE-005/006/007/008) ke nilai seed sehingga demo dapat dijalankan
    ulang dari kondisi awal kapan saja.
    """
    reset_demo_data()
    return {
        "ok": True,
        "message": "Data demo dikembalikan ke kondisi seed awal",
        "is_simulation": True,
    }
