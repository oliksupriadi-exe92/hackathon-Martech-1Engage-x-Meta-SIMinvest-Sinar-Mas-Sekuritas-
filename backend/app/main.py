from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.db.session import check_db_connection
from app.api import routes_applicants, routes_recovery_cases, routes_simulator, routes_funnel, routes_dashboard, routes_stream, routes_demo

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    description="Prototype SIM Recovery Agent dengan Modul FraudShield (data simulasi).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check() -> dict:
    """Endpoint pemeriksaan kesehatan aplikasi dan koneksi PostgreSQL."""
    db_ok, db_error = check_db_connection()
    return {
        "status": "ok" if db_ok else "degraded",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "database": "connected" if db_ok else "disconnected",
        "database_error": db_error if settings.DEBUG and not db_ok else None,
        "is_simulation": settings.IS_SIMULATION,
    }


# Include routers
app.include_router(routes_applicants.router)
app.include_router(routes_recovery_cases.router)
app.include_router(routes_simulator.router)
app.include_router(routes_funnel.router)
app.include_router(routes_dashboard.router)
app.include_router(routes_stream.router)
app.include_router(routes_demo.router)