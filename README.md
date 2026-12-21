# SIM Recovery Agent (dengan Modul FraudShield)

Prototype hackathon Martech (1Engage x Meta) untuk SIMinvest (Sinar Mas Sekuritas). Seluruh data adalah simulasi/dummy.

## Prasyarat
- Python 3.11+
- PostgreSQL 16 (via Docker Compose **atau** instalasi PostgreSQL lokal)

## 1. Setup Environment
Salin `.env.example` menjadi `.env`:
```powershell
Copy-Item .env.example .env
```

## 2. Jalankan PostgreSQL

### Opsi A — Docker Compose (jika Docker tersedia)
```powershell
docker compose up -d
```
Migrasi awal (`001_initial_schema.sql`) otomatis dijalankan saat container pertama kali dibuat.

### Opsi B — Alternatif PostgreSQL Lokal (Windows, tanpa Docker)
1. Install PostgreSQL 16 via `winget`:
   ```powershell
   winget install PostgreSQL.PostgreSQL.16
   ```
   (Atau unduh installer resmi dari https://www.postgresql.org/download/windows/)
2. Buat database dan user sesuai `.env`:
   ```sql
   CREATE USER sim_user WITH PASSWORD 'sim_password';
   CREATE DATABASE sim_recovery OWNER sim_user;
   ```
3. Jalankan migrasi skema via Python (lihat langkah 3–4).

## 3. Setup Backend FastAPI
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 4. Jalankan Migrasi & Seed Data
Dari folder `backend/` (dengan `.venv` aktif):
```powershell
python -m app.db.migrate
python -m app.seed.seed_data
```

## 5. Jalankan Server & Test
```powershell
# Jalankan unit test
pytest

# Jalankan API server
uvicorn app.main:app --reload --port 8000
```

Cek health endpoint:
```powershell
Invoke-RestMethod http://localhost:8000/health
```

## 6. Verifikasi Query Seed
Jalankan query berikut di PostgreSQL (`psql` atau pgAdmin) untuk memastikan hitungan tabel seed sesuai `docs/API_DATABASE.md`:
```sql
SELECT event_name, COUNT(DISTINCT applicant_id) AS applicant_count
FROM funnel_events
WHERE cohort_label = 'simulation'
GROUP BY event_name
ORDER BY applicant_count DESC;
```
