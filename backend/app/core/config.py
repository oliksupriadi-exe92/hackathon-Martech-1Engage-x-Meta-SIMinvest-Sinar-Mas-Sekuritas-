from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Cari .env di root project (dua tingkat di atas backend/app/core/)
ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Konfigurasi aplikasi yang dibaca dari environment / file .env."""

    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "SIM Recovery Agent"
    APP_ENV: str = "development"
    DEBUG: bool = True
    IS_SIMULATION: bool = True

    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "sim_recovery"
    POSTGRES_USER: str = "sim_user"
    POSTGRES_PASSWORD: str = "sim_password"
    DATABASE_URL: str | None = None

    AI_PROVIDER: str = "fallback"
    AI_API_KEY: str = ""

    @property
    def sqlalchemy_database_url(self) -> str:
        """Gunakan DATABASE_URL jika tersedia, atau rakit dari variabel POSTGRES_*."""
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return (
            f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
