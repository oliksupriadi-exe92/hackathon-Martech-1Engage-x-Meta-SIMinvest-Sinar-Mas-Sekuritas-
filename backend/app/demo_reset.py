"""Reset data demo ke kondisi awal (idempotent).

Jalankan migrasi skema lalu ulang seed.sql sehingga semua data
kembali ke kondisi seed awal (100 applicants, funnel 100→42→9→7→5→3,
4 recovery case: CASE-005/006/007/008).

seed.sql menggunakan ON CONFLICT DO NOTHING, sehingga state yang berubah
selama demo (mis. guided_resubmission → opted_out) tidak dikembalikan
oleh seed itu sendiri. Fungsi restore_demo_state() di bawah ini memaksa
4 recovery case dan applicant terkait kembali ke nilai seed setelah seed
berjalan, sehingga reset benar-benar bersih untuk demo berikutnya.

Usage (di folder backend, .venv aktif):
    python -m app.demo_reset
"""

from app.db.migrate import run_migrations
from app.seed.seed_data import run_seed
from app.db.session import engine

# Nilai seed kanonik per docs/API_DATABASE.md (tabel recovery_cases + applicants).
CASE_SEED_STATE = {
    # case_ref: (state, priority, next_action, recovery_score, fraud_risk)
    "CASE-005": ("funding_guidance", "P3", "funding_guidance", None, "low"),
    "CASE-006": ("guided_resubmission", "P2", "resubmit_document", 84, "low"),
    "CASE-007": ("human_review", "P1", "needs_human_review", 55, "medium"),
    "CASE-008": ("human_review", "P1", "needs_human_review", 20, "high"),
}

APPLICANT_SEED_STATE = {
    # external_ref: status
    "APP-005": "first_transaction_pending",
    "APP-006": "kyc_rejected",
    "APP-007": "kyc_rejected",
    "APP-008": "kyc_stuck",
}


def restore_demo_state() -> None:
    """Memaksa 4 recovery case dan applicant demo kembali ke nilai seed."""
    raw_conn = engine.raw_connection()
    try:
        with raw_conn.cursor() as cur:
            for case_ref, (state, priority, next_action, score, risk) in CASE_SEED_STATE.items():
                cur.execute(
                    """
                    UPDATE recovery_cases
                    SET state = %s, priority = %s, next_action = %s,
                        recovery_score = %s, fraud_risk = %s, resolved_at = NULL
                    WHERE case_ref = %s
                    """,
                    (state, priority, next_action, score, risk, case_ref),
                )
            for external_ref, status in APPLICANT_SEED_STATE.items():
                cur.execute(
                    "UPDATE applicants SET status = %s WHERE external_ref = %s",
                    (status, external_ref),
                )
        raw_conn.commit()
    finally:
        raw_conn.close()


def reset_demo_data() -> None:
    """Kembalikan database ke kondisi seed awal."""
    print("Menjalankan migrasi skema...")
    run_migrations()
    print("Migrasi selesai.")

    print("Menjalankan ulang seed data simulasi...")
    run_seed()
    print("Seed data simulasi berhasil diulang.")

    print("Memulihkan state 4 case demo ke kondisi awal...")
    restore_demo_state()
    print("State pemulihan selesai. Siap untuk demo.")


if __name__ == "__main__":
    reset_demo_data()
