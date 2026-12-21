from pathlib import Path

from app.db.session import engine

SEED_SQL_PATH = Path(__file__).resolve().parent / "seed.sql"


def run_seed() -> None:
    """Jalankan seed.sql ke PostgreSQL (idempotent)."""
    sql_text = SEED_SQL_PATH.read_text(encoding="utf-8")
    raw_conn = engine.raw_connection()
    try:
        with raw_conn.cursor() as cur:
            cur.execute(sql_text)
        raw_conn.commit()
    finally:
        raw_conn.close()


if __name__ == "__main__":
    run_seed()
    print("Seed data simulasi berhasil dijalankan.")
