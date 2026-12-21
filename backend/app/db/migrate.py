from pathlib import Path

from app.db.session import engine

MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


def run_migrations() -> list[str]:
    """Jalankan seluruh file .sql di folder migrations secara berurutan."""
    sql_files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    executed: list[str] = []

    raw_conn = engine.raw_connection()
    try:
        with raw_conn.cursor() as cur:
            for sql_file in sql_files:
                cur.execute(sql_file.read_text(encoding="utf-8"))
                executed.append(sql_file.name)
        raw_conn.commit()
    finally:
        raw_conn.close()

    return executed


if __name__ == "__main__":
    applied = run_migrations()
    print(f"Migrasi selesai: {applied}")
