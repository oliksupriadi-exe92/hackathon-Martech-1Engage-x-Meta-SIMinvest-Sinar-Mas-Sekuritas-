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

## 7. Persiapan Demo (Reset Data & Alur Demo)

### Reset data demo ke kondisi awal
Semua data simulasi dapat dikembalikan ke kondisi seed awal kapan saja (migrasi → ulang seed → pulihkan state 4 case demo):

**Via CLI (folder `backend`, `.venv` aktif):**
```powershell
python -m app.demo_reset
```

**Via UI:** buka halaman **Dashboard Funnel** dengan role `admin_marketing` (`X-Role: admin_marketing`), lalu klik tombol **Reset Data Demo**. Konfirmasi akan mengembalikan semua case ke kondisi seed dan memuat ulang halaman.

### 4 skenario divalidasi dalam demo

| # | Skenario | Pendaftar / Case | Alur | Hasil |
|---|----------|------------------|------|-------|
| A | KTP buram dipulihkan lewat WhatsApp | APP-006 (Raka) / CASE-006 | `guided_resubmission` → webhook `button_clicked` (resubmit_document) → unggah ulang KYC → webhook `document_uploaded` → validasi `passed` → `funding_guidance` | ✅ Berhasil — KYC `kyc_approved`, state `funding_guidance`, event `kyc_resubmitted` + `kyc_approved` |
| B | Disetujui belum transaksi dipandu ke transaksi pertama | APP-005 / CASE-005 | `funding_guidance` → webhook `button_clicked` (first_transaction_guidance) → `first_transaction_pending` | ✅ Berhasil — state `first_transaction_pending` |
| C | Indikasi fraud masuk Recovery Queue & keputusan staf | APP-008 (Dito) / CASE-008 | `human_review` (fraud_risk `high`) → keputusan staf `resolve_no_recovery` → `resolved` | ✅ Berhasil — state `resolved` |
| D | Perbandingan funnel sebelum vs sesudah | — | `GET /api/v1/dashboard/funnel` + `GET /api/v1/dashboard/impact-report` (role admin_marketing) | ✅ Berhasil — before: 100/42/9/7/5/3; after demo: kyc approved 6 (CASE-006 bertambah) |

### Checklist persiapan demo (dari `docs/PLAN.md` §5)
- [ ] Python, FastAPI, React, Tailwind CSS, PostgreSQL tersedia di laptop presentasi
- [ ] Migration berjalan dari database kosong; seed dimuat tanpa duplikat
- [ ] Query validasi seed: 100 install → 42 homepage → 9 KYC → 7 selesai → 5 approved → 3 transaksi pertama
- [ ] CASE-005/006/007/008 tersedia dengan external ref dan status yang benar (gunakan `python -m app.demo_reset` jika perlu)
- [ ] Semua file KTP/selfie memakai `file_ref` dummy; tidak ada data nasabah nyata di repository
- [ ] `GET /api/v1/dashboard/funnel` dan `GET /api/v1/dashboard/impact-report` menampilkan label simulasi
- [ ] Semua layar menampilkan `SimulationBanner` ("Data simulasi")
- [ ] Backup screenshot/video siap jika live demo gagal

Catatan: semua angka, skor, dan perbandingan adalah data simulasi/asumsi untuk prototype hackathon, bukan hasil produksi.
