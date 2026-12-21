# PROGRESS — SIM Recovery Agent (dengan Modul FraudShield)

## Tahap Saat Ini
- **Tahap:** Tahap 1 — Setup Project & Database (Selesai di level kode & unit test; menunggu PostgreSQL lokal/Docker untuk eksekusi migrasi & seed)

## Selesai
- Struktur folder `backend/` dan `frontend/` sesuai `docs/ARCHITECTURE.md`.
- `.gitignore`, `.env.example`, `docker-compose.yml`, dan `README.md`.
- Konfigurasi FastAPI (`backend/app/core/config.py`), session PostgreSQL (`backend/app/db/session.py`), dan endpoint `GET /health` (`backend/app/main.py`).
- Migrasi SQL seluruh 11 tabel kanonik (`backend/app/db/migrations/001_initial_schema.sql`) + runner Python (`backend/app/db/migrate.py`).
- Seed SQL (`backend/app/seed/seed.sql`) + runner Python (`backend/app/seed/seed_data.py`) untuk 100 pendaftar, funnel brief, `CASE-005` (`APP-005`), `CASE-006` (`APP-006`), `CASE-007` (`APP-007`), `CASE-008` (`APP-008`), consent, conversation, dan pesan awal.
- Unit test `/health` (`backend/tests/test_health.py`): 2 passed.

## Berikutnya
- Menjalankan PostgreSQL lokal (atau Docker) dan mengeksekusi `python -m app.db.migrate` serta `python -m app.seed.seed_data`.
- Lanjut ke tahap berikutnya: endpoint `/api/v1/applicants`, `/api/v1/recovery-cases/{case_id}`, dan `/api/v1/dashboard/funnel`.

## Cara Menjalankan
1. Salin `.env.example` menjadi `.env`.
2. Jalankan PostgreSQL (`docker compose up -d` atau PostgreSQL 16 lokal).
3. Di `backend/`: aktifkan `.venv`, jalankan `python -m app.db.migrate` lalu `python -m app.seed.seed_data`.
4. Jalankan `uvicorn app.main:app --reload --port 8000` dan cek `http://localhost:8000/health`.

## Masalah Terbuka
- Docker dan `psql` belum terpasang di mesin lokal, sehingga migrasi & seed PostgreSQL belum dijalankan langsung ke DB hidup pada mesin ini.
