# Progress Log

## Tahap 1 — MVP Fondasi Data dan API ✅ SELESAI

**Tanggal:** 2026-12-22

### Yang Telah Diselesaikan
- [x] Struktur folder backend sesuai ARCHITECTURE.md
- [x] FastAPI health check (`/health`) berjalan, DB connected
- [x] Konfigurasi dari `.env` (pydantic-settings), `.env.example` ada, `.env` di .gitignore
- [x] PostgreSQL 16 lokal berjalan (service Windows)
- [x] Migrasi skema 11 tabel kanonik (API_DATABASE.md)
- [x] Seed data 100 pendaftar mengikuti funnel brief (100→42→9→7→5→3 + recovery events)
- [x] APP-005: `funding_guidance`, consent, conversation, pesan awal pendanaan
- [x] APP-006: `KTP_BLURRY` → recovery_started, kyc_resubmitted, kyc_approved (recovery)
- [x] APP-008: `KYC_STUCK` + FraudShield `possible_identity_fraud_indicator`, `IDENTITY_FIELDS_INCONSISTENT`, `high`, 3 signals
- [x] README.md dengan cara menjalankan lengkap
- [x] Unit test health check lolos (2/2 passed)

### Struktur Project
```
backend/
├── app/
│   ├── api/           # (kosong - untuk Tahap 2+)
│   ├── core/
│   │   └── config.py  # Settings dari .env
│   ├── db/
│   │   ├── session.py # SQLAlchemy engine, check_db_connection
│   │   ├── migrate.py # Jalankan migration SQL
│   │   └── migrations/001_initial_schema.sql
│   ├── seed/
│   │   ├── seed_data.py
│   │   └── seed.sql   # Seed lengkap 100 applicants + funnel + cases + fraud_checks
│   ├── fraudshield/   # (kosong - untuk Tahap 2)
│   ├── ai_agent/      # (kosong - untuk Tahap 3)
│   ├── channels/      # (kosong - untuk Tahap 3)
│   ├── scheduler/     # (kosong - untuk Tahap 5+)
│   ├── realtime/      # (kosong - untuk Tahap 4+)
│   ├── schemas/       # (kosong - untuk Tahap 2+)
│   ├── services/      # (kosong - untuk Tahap 2+)
│   └── main.py        # FastAPI app + /health
├── tests/test_health.py
├── requirements.txt
└── .venv/
```

### Cara Menjalankan
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m app.db.migrate
python -m app.seed.seed_data
pytest
uvicorn app.main:app --reload --port 8000
# Test: Invoke-RestMethod http://localhost:8000/health
```

### Masalah Terbuka
- Belum ada endpoint API (`/api/v1/...`) — untuk Tahap 3
- Belum ada WhatsApp Simulator, AI Agent — untuk Tahap 3
- Belum ada Frontend React — untuk Tahap 4

---

## Tahap 2 — Engine Deteksi ✅ SELESAI

**Tanggal:** 2026-12-22

### Yang Telah Diselesaikan
- [x] KYC Reason Classifier (7 reason_code: KTP_BLURRY, SELFIE_BLURRY, NPWP_MISMATCH, BANK_INFO_MISMATCH, KYC_STUCK, APPROVED_NO_FUNDING, FUNDED_NO_FIRST_TRANSACTION)
- [x] FraudShield rule engine (6 trigger codes, 3 fraud_risk levels, 3 classifications, signals dengan severity)
- [x] FraudShield fallback aman (needs_more_information + needs_human_review)
- [x] Recovery Orchestrator (gabungan KYC + FraudShield → RecoveryDecision dengan matriks keputusan DETECTION.md 5.3)
- [x] Recovery Score 0-100 dengan 4 komponen (base_reason, user_engagement, data_completeness, model_probability)
- [x] Unit tests lolos 26/26:
  - KYC Classifier: 10 test (4 skenario utama + edge cases)
  - FraudShield: 7 test (no signals, single/multiple identity signals, quality-only, device sharing, repeated failures, fallback)
  - Recovery Orchestrator: 9 test (AUTOMATIC_RECOVERY, LIMITED_RECOVERY, STAFF_REVIEW, HOLD_AND_ESCALATE, default fraud, low score)

### File Baru Tahap 2
```
backend/
├── app/
│   ├── fraudshield/
│   │   ├── __init__.py
│   │   ├── rules.py       # Rule engine: 6 trigger codes, evaluasi sinyal
│   │   ├── scoring.py     # Assess fraudshield: classification, risk, signals, action
│   │   ├── fallback.py    # Fallback aman jika engine gagal
│   │   └── engine.py      # Public API re-export
│   ├── schemas/
│   │   ├── kyc.py         # ReasonCode, NextAction, KYCClassification, Request
│   │   ├── fraudshield.py # FraudClassification, FraudTriggerCode, FraudRisk, Assessment, Request
│   │   └── recovery.py    # RecoveryState, Decision, Priority, Score, Thresholds, Weights
│   ├── services/
│   │   ├── kyc_classifier.py       # Classifier dengan prioritas DETECTION.md 1.2
│   │   └── recovery_orchestrator.py # Orchestrator: KYC + FraudShield → Decision
├── tests/
│   ├── test_kyc_classifier.py
│   ├── test_fraudshield.py
│   └── test_recovery_orchestrator.py
```

### Cara Menjalankan Test
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -v
# Expected: 26 passed
```

---

## Tahap 3 — API Endpoint & AI Agent (BERIKUTNYA)

**Target:** FastAPI routes + AI Agent simulasi
- [ ] API routes: /applicants, /kyc/submissions, /recovery/cases, /fraud/checks, /conversations
- [ ] AI Agent: context builder, system prompt, fallback templates
- [ ] WhatsApp Simulator web UI (React)
- [ ] Integrasi end-to-end: seed → classify → fraudshield → orchestrate → message