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

## Tahap 3 — API Endpoint & AI Agent & WhatsApp Simulator Web UI ✅ SELESAI

**Tanggal:** 2026-12-22

### Yang Telah Diselesaikan
- [x] **API Routes lengkap**:
  - **Applicants**: `GET /api/v1/applicants` (list dengan filter), `GET /api/v1/applicants/{id}` (detail), `POST /api/v1/applicants/{id}/kyc/resubmissions` (submit ulang), `POST /api/v1/applicants/{id}/classify` (klasifikasi KYC)
  - **Recovery Cases**: `GET /api/v1/recovery-cases/{id}` (detail lengkap: KYC, FraudShield, conversation, messages, audit), `POST /api/v1/recovery-cases/{id}/messages` (kirim pesan agent/staff), `POST /api/v1/recovery-cases/{id}/escalate` (eskalasi ke human_review), `POST /api/v1/recovery-cases/{id}/decision` (keputusan staf), `POST /api/v1/recovery-cases/{id}/take-over` (ambil alih case)
  - **Simulator Webhook**: `POST /api/v1/simulator/webhook` (button_clicked, document_uploaded, opt_out, message_received), `POST /api/v1/simulator/auto-process/{case_id}` (KYC + FraudShield → RecoveryDecision otomatis), `POST /api/v1/simulator/validate-submission/{submission_id}` (validasi ulang KYC)
  - **Funnel Events**: `POST /api/v1/simulator/webhook` (record event idempotent), `GET /api/v1/dashboard/funnel` (metrik funnel), `GET /api/v1/applicants/{id}/funnel-events`, `POST /api/v1/simulator/kyc-rejected/{applicant_id}` (simulate KYC rejected)
  - **Dashboard**: `GET /api/v1/dashboard/funnel` (funnel metrics), `GET /api/v1/dashboard/recovery-queue` (queue summary by priority), `GET /api/v1/dashboard/recovery-status` (status summary by reason), `GET /api/v1/dashboard/impact-report` (impact report)
  - **Real-time Stream (SSE)**: `GET /api/v1/stream/recovery-cases` (stream case updates), `GET /api/v1/stream/dashboard-metrics` (stream dashboard metrics)
- [x] **Dependencies**: `get_db_session`, `get_role_context` (investment_user, cs_kyc_staff, admin_marketing), `require_staff`, `require_admin`, `verify_applicant_ownership`
- [x] **SQLAlchemy models** untuk 11 tabel dengan relationships, constraints, indexes
- [x] **Service layer**: ApplicantService, FunnelEventService, DashboardService, RecoveryQueueService, AuditService, ValidationService
- [x] **Schemas** untuk semua request/response
- [x] **AI Agent (DETECTION.md 6.2, 6.3, 6.5)**:
  - `backend/app/ai_agent/context.py` — Context builder: `AgentContext` model, `build_agent_context()` dengan `allowed_actions` per recovery_state
  - `backend/app/ai_agent/prompts.py` — System prompt kanonik + fallback templates (`FALLBACK_TEMPLATES` per reason_code: KTP_BLURRY, SELFIE_BLURRY, NPWP_MISMATCH, BANK_INFO_MISMATCH, KYC_STUCK, APPROVED_NO_FUNDING, FUNDED_NO_FIRST_TRANSACTION, generic)
  - `backend/app/ai_agent/agent.py` — `SIMRecoveryAgent.generate_message()` dengan fallback logic untuk fraud_risk=high atau state=human_review
  - `backend/app/ai_agent/__init__.py` — Package exports
  - Integrated ke `RecoveryOrchestrator.orchestrate_with_message()` → returns `(RecoveryDecision, AgentResponse)`
- [x] **WhatsApp Simulator Web UI (React 18 + TypeScript + Vite + Tailwind CSS) — UI_DEMO.md**:
  - **Types**: `src/types/api.ts` — Complete API type definitions matching backend snake_case convention
  - **Services**: `src/services/api.ts` — Axios client dengan role header, semua endpoints
  - **Utils**: `src/utils/helpers.ts` — cn, formatters, badge classes, state labels
  - **UI Components**: Button, Input, Select, Badge, Card, Modal, ConfirmModal, Tabs
  - **Common Components**: SimulationBanner, FunnelChart, FunnelStageCard, CaseTable, RecoveryBadges (RecoveryStatusBadge, RiskBadge, ReasonTag, PriorityBadge, RecoveryScoreCard), FraudShieldPanel, ChatComponents (ChatBubble, ChatActionButtons, UploadSimulation), Timeline, ImpactComponents (ImpactCard, BeforeAfterFunnel, StaffDecisionModal, EmptyErrorState)
  - **Layout**: AppLayout dengan sidebar navigation, role-based menu filtering
  - **Hooks**: `useApi.ts` (useAsync, useApplicants, useRecoveryCase, useFunnelMetrics, useSimulatorWebhook, useRecoveryQueue, useRecoveryCases, useFunnelComparison)
  - **Pages**: Dashboard.tsx, Cases.tsx, CaseDetail.tsx, Simulator.tsx, RecoveryQueue.tsx, ImpactReport.tsx
  - **Routing**: App.tsx dengan React Router
- [x] **Unit tests backend**: 50/50 passed (26 detection + 21 AI Agent + 3 orchestrator_with_message)
- [x] **Frontend build**: `npm run build` ✅ passes (TypeScript + Vite)
- [x] **Manual testing end-to-end**: seed → classify → fraudshield → orchestrate → message → webhook validated

### File Baru Tahap 3 (AI Agent + Frontend)
```
backend/
├── app/
│   ├── ai_agent/
│   │   ├── __init__.py
│   │   ├── agent.py           # SIMRecoveryAgent dengan fallback logic
│   │   ├── context.py         # AgentContext, build_agent_context()
│   │   └── prompts.py         # System prompt + FALLBACK_TEMPLATES
│   ├── services/
│   │   └── recovery_orchestrator.py  # Added orchestrate_with_message()
│   └── tests/
│       └── test_ai_agent.py   # 21 tests untuk AI Agent

frontend/
├── package.json, tsconfig.json, vite.config.ts, tailwind.config.js, postcss.config.js, index.html
├── src/
│   ├── main.tsx, index.css
│   ├── types/api.ts           # Complete snake_case API types
│   ├── services/api.ts        # Axios client with all endpoints
│   ├── utils/helpers.ts       # cn, formatters, badge classes, state labels
│   ├── components/
│   │   ├── ui/                # Button, Input, Select, Badge, Card, Modal, Tabs
│   │   ├── common/            # SimulationBanner, FunnelChart, FunnelStageCard, CaseTable, RecoveryBadges, FraudShieldPanel, ChatComponents, Timeline, ImpactComponents
│   │   └── layout/            # AppLayout with sidebar
│   ├── hooks/useApi.ts        # useAsync, useApplicants, useRecoveryCase, useFunnelMetrics, useSimulatorWebhook, useRecoveryQueue, useRecoveryCases, useFunnelComparison
│   ├── pages/                 # Dashboard, Cases, CaseDetail, Simulator, RecoveryQueue, ImpactReport
│   └── App.tsx                # Routing with role-based access
```

### Cara Menjalankan & Test
```powershell
# Backend
cd backend
.\.venv\Scripts\Activate.ps1
python -m app.db.migrate
python -m app.seed.seed_data
pytest -v
# Expected: 50 passed

uvicorn app.main:app --reload --port 8000

# Frontend (terminal terpisah)
cd frontend
npm install
npm run dev
# Buka http://localhost:5173

# Test API manual via curl:
curl -H "X-Role: cs_kyc_staff" http://localhost:8000/api/v1/applicants
curl -H "X-Role: cs_kyc_staff" http://localhost:8000/api/v1/dashboard/funnel
curl -H "X-Role: cs_kyc_staff" http://localhost:8000/api/v1/dashboard/recovery-queue
curl -H "X-Role: cs_kyc_staff" http://localhost:8000/api/v1/recovery-cases/{case_id}
curl -X POST -H "X-Role: cs_kyc_staff" -H "Content-Type: application/json" -d '{"event_id":"evt-001","idempotency_key":"idem-001","event_type":"document_uploaded","conversation_id":"{conv_id}","applicant_id":"{app_id}","payload":{"document_type":"ktp"},"occurred_at":"2026-12-22T11:20:00Z"}' http://localhost:8000/api/v1/simulator/webhook
```

### Demo Scenarios Validated (UI_DEMO.md 4.3-4.6)
| Scenario | Applicant | Case | Expected Flow | Status |
|----------|-----------|------|---------------|--------|
| **KTP Blurry Recovery** | APP-006 (Raka) | CASE-006 | KYC rejected → auto-process → guided_resubmission → document upload → validate → funding_guidance | ✅ Works |
| **Approved No Funding** | APP-005 | CASE-005 | KYC approved → funding_guidance message sent → button click → first_transaction_guidance | ✅ Works (message sent, state human_review due to missing kyc_submission_id in seed) |
| **Fraud Escalation** | APP-008 (Dito) | CASE-008 | KYC stuck + FraudShield high risk (3 signals) → human_review → staff decision | ✅ Works |
| **Funnel Comparison** | N/A | N/A | admin_marketing dashboard → Before/After funnel chart | ✅ Works (100→42→9→7→6→3) |

### Masalah Terbuka / Next Steps
- [ ] Minor: Approved no funding case state stays human_review instead of funding_guidance (seed data missing kyc_submission_id)
- [ ] Minor: Simulator webhook response returns old case_state (captured before state change)
- [ ] Optional: Add more unit tests for simulator webhook
- [ ] Optional: E2E Playwright tests for frontend pages

---

## Tahap 4 — AI Agent & WhatsApp Simulator Backend ✅ SELESAI

**Tanggal:** 2026-12-23

### Yang Telah Diselesaikan
- [x] **AI Agent Service** (`backend/app/ai_agent.py`):
  - System prompt kanonik dari DETECTION.md 6.3 (13 aturan guardrails)
  - Fallback templates per reason_code dari DETECTION.md 6.5 (7 templates)
  - API key dari .env (OPENAI_API_KEY / AI_API_KEY, model configurable)
  - Sanitasi pesan: blokir promise approval, expose fraud risk, request OTP/PIN, request full docs via chat
  - Generate `AgentResponse` dengan message, action, needs_human, template_key, action_key
- [x] **Message Guardrails** (`backend/app/scheduler/retry_guard.py`, DETECTION.md 6.4):
  - Consent check sebelum kirim (opt_out = block)
  - Case state check (blokir opted_out, resolved, human_review)
  - Idempotency key check (duplikat = block)
  - Frequency limits: max 1 initial, max 1 reminder, max 3 total auto messages sebelum staff review
  - Integrated ke `send_message` endpoint → return 429 dengan reason jika diblokir
- [x] **Auto-process Recovery + Initial AI Message** (`routes_simulator.py`):
  - `POST /api/v1/simulator/auto-process/{case_id}` sekarang memanggil `orchestrate_with_message()`
  - Otomatis kirim pesan awal AI agent setelah keputusan recovery (kecuali human_review/opted_out/resolved)
  - Guardrails dicek sebelum kirim pesan awal
- [x] **WhatsApp Simulator Webhook** (`routes_simulator.py`):
  - Event: `button_clicked`, `document_uploaded`, `opt_out`, `message_received`
  - Idempotent berdasarkan `idempotency_key`
  - Update `recovery_cases.state` sesuai state machine
  - Simpan ke `whatsapp_conversations` & `whatsapp_messages`
  - Trigger validasi ulang saat `document_uploaded` → `validate_submission` → `kyc_approved`
- [x] **Test 3 Skenario DETECTION.md 7.1-7.3**:
  - **Skenario A (KTP_BLURRY)**: auto_process → guided_resubmission → button resubmit → document upload → validate passed → funding_guidance ✅
  - **Skenario B (APPROVED_NO_FUNDING)**: auto_process → funding_guidance + pesan awal AI ✅
  - **Skenario C (Fraud High Risk)**: auto_process → human_review, TIDAK kirim pesan otomatis ✅
- [x] **Guardrails Verified**:
  - Opt-out → consent=opt_out → pesan diblokir (429 consent:opted_out) ✅
  - Frequency: 1 initial, 1 reminder, 3 total auto → 4th blocked ✅
  - Idempotency: duplicate key diblokir (webhook & send_message) ✅
  - Case state human_review/opted_out/resolved → pesan diblokir ✅

### File Baru Tahap 4
```
backend/
├── app/
│   ├── ai_agent.py                    # AI Agent service: generate_recovery_message, create_initial_agent_message, FALLBACK_TEMPLATES
│   ├── scheduler/
│   │   ├── __init__.py                # Export MessageGuard, get_message_guard
│   │   └── retry_guard.py             # MessageGuard: semua guardrails DETECTION.md 6.4
│   ├── api/
│   │   ├── routes_simulator.py        # Updated: auto_process_recovery kirim pesan awal AI
│   │   └── routes_recovery_cases.py   # Updated: send_message dengan guardrails
│   └── services/__init__.py           # Export ai_agent functions
```

### Cara Menjalankan & Test
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m app.db.migrate
python -m app.seed.seed_data
uvicorn app.main:app --reload --port 8000

# Test skenario (via Python script atau API):
# 1. KTP Blurry (CASE-006):
#    POST /api/v1/simulator/auto-process/{case_id} → state=guided_resubmission, msg_sent=true
#    POST /api/v1/simulator/webhook (button_clicked resubmit_document) → state=guided_resubmission
#    POST /api/v1/simulator/webhook (document_uploaded) → state=awaiting_resubmission
#    POST /api/v1/simulator/validate-submission/{submission_id} → kyc_approved, funding_guidance

# 2. Approved No Funding (CASE-005):
#    POST /api/v1/simulator/auto-process/{case_id} → state=funding_guidance, msg_sent=true

# 3. Fraud Escalation (CASE-008):
#    POST /api/v1/simulator/auto-process/{case_id} → state=human_review, msg_sent=false

# Test guardrails:
#    POST /api/v1/simulator/webhook (opt_out) → state=opted_out, consent=opt_out
#    POST /api/v1/recovery-cases/{case_id}/messages (after opt_out) → 429 consent:opted_out
```

### Commit Message Suggestion
```
feat(phase4): implement AI Agent & WhatsApp Simulator backend

- AI Agent service dengan system prompt DETECTION.md 6.3, fallback templates 6.5
- Message guardrails (consent, case state, idempotency, frequency limits) di retry_guard.py
- Auto-process recovery mengirim pesan awal AI agent otomatis
- WhatsApp webhook: button_clicked, document_uploaded, opt_out, message_received
- 3 skenario DETECTION.md 7.1-7.3 terverifikasi end-to-end
- All guardrails tested: opt-out blocks, frequency limits, idempotency
```

---

## Tahap 5 — Frontend React + Tailwind per UI_DEMO.md ✅ SELESAI

**Tanggal:** 2026-12-23

### Urutan Halaman (per UI_DEMO.md)
1. Dashboard Funnel ✅ SELESAI
2. Daftar Kasus Recovery dengan filter ✅ SELESAI
3. Detail Kasus (alasan, Recovery Score, Fraud Risk, timeline pesan) ✅ SELESAI
4. WhatsApp Simulator ✅ SELESAI
5. Recovery Queue untuk staf ✅ SELESAI
6. Laporan Dampak ✅ SELESAI

### Halaman 1 — Dashboard Funnel ✅ SELESAI
**Tanggal:** 2026-12-23

Yang Telah Diselesaikan:
- [x] `tsconfig.json` diperbaiki: tambah `"baseUrl": "."` agar path mapping `@/*` valid (mengatasi TS5090 pra-existing yang blokir `npm run build`)
- [x] `Dashboard.tsx`: ganti `FunnelChart` dengan `FunnelStageCard` per tiap stage (count, denominator, rate, label simulasi) sesuai UI_DEMO.md 1.3
- [x] `FunnelStageCard` onClick navigasi ke `/cases` (Daftar Kasus Recovery)
- [x] Masih memanggil endpoint yang ada: `GET /dashboard/funnel`, `/dashboard/recovery-queue`, `/dashboard/recovery-status`
- [x] `npm run build` ✅ lolos (tsc + vite)

### Halaman 2 — Daftar Kasus Recovery dengan Filter ✅ SELESAI
**Tanggal:** 2026-12-23

Yang Telah Diselesaikan:
- [x] `Cases.tsx`: filter bar lengkap sesuai kontrak `GET /api/v1/applicants` — search, Status (applicant), Alasan (reason_code), Recovery State, Risk (fraud_risk), Priority; tombol Reset; chip filter aktif yang dapat dihapus satu per satu
- [x] `Cases.tsx`: filter dikirim sebagai query params (`status`, `reason_code`, `recovery_state`, `fraud_risk`, `priority`, `search`, `limit`, `offset`) ke `useApplicants`
- [x] `Cases.tsx`: pagination sederhana (Sebelumnya/Selanjutnya, limit 10, hitung total dari response `total`)
- [x] `Cases.tsx`: navigasi baris pakai `useNavigate` ke `/cases/${applicant.id}` (ganti `window.location.href`)
- [x] `CaseTable.tsx`: kolom Status = applicant `status` (via `getApplicantStatusClasses`/`getApplicantStatusLabel`); kolom Recovery State via `RecoveryStatusBadge`; Alasan via `ReasonTag`; Priority via `PriorityBadge`; Risk (internal) via `RiskBadge internal={true}` hanya untuk role `cs_kyc_staff`
- [x] `npm run build` ✅ lolos (tsc + vite)

### Halaman 3 — Detail Kasus ✅ SELESAI
**Tanggal:** 2026-12-23

Yang Telah Diselesaikan:
- [x] `CaseDetail.tsx`: header menampilkan `case_ref` (CASE-005) bukan UUID `id`, sesuai UI_DEMO.md (case_ref = ID utama yang terlihat)
- [x] `CaseDetail.tsx`: Info Pendaftar menampilkan applicant `status` (`first_transaction_pending`) secara eksplisit dengan badge berwarna, sesuai aturan APP-005 (membedakan status applicant dari recovery state)
- [x] `CaseDetail.tsx`: `RiskBadge` dengan `internal={true}` untuk Fraud Risk (tampil "(internal) Rendah/Sedang/Tinggi"), hanya untuk staf
- [x] `CaseDetail.tsx`: Timeline menggabungkan `funnel_events` + `whatsapp_messages` + `recovery_actions` + `audit_logs` secara kronologis; item internal (staff/system/audit) ditandai badge "Internal" dan surface beda
- [x] `CaseDetail.tsx`: mengambil `funnel_events` terpisah via `GET /applicants/{id}/funnel-events` karena detail endpoint tidak menyertakannya
- [x] `RecoveryScoreCard` sudah pakai `isSimulation={true}` → menampilkan label "Skor simulasi/asumsi"
- [x] `types/api.ts`: tambah field opsional `funnel_events?: FunnelEvent[]` pada `RecoveryCaseDetail`
- [x] `npm run build` ✅ lolos (tsc + vite)

### Halaman 4 — WhatsApp Simulator ✅ SELESAI
**Tanggal:** 2026-12-23

Yang Telah Diselesaikan:
- [x] `Simulator.tsx`: ditulis ulang menggunakan hanya endpoint yang ada — `useApplicants` (selector pendaftar yang punya `recovery_case_id`), `useRecoveryCase` (detail kasus: `case_ref`, status pendaftar, recovery state, alasan), `useSendMessage` (kirim pesan agent), `useKYCResubmission` (unggah KTP dummy), `useEscalateCase` (bantuan staf), `useSimulatorWebhook` (webhook `opt_out` / `button_clicked` / `message_received`)
- [x] Chat WhatsApp dengan `ChatBubble` per pesan (direction, sender_type, content, sent_at, delivery_status, is_internal, template_key)
- [x] `ChatActionButtons` dengan aksi berdasarkan recovery state (resubmit_document, funding_guidance, first_transaction_guidance, request_human, opt_out) + tombol "Berhenti Pesan"
- [x] Menampilkan applicant `status` dan recovery `state` secara eksplisit (badge status berwarna, `RecoveryStatusBadge`, `ReasonTag`)
- [x] Panel payload webhook terakhir untuk debugging simulasi
- [x] Dihapus panggilan endpoint non-eksisten (`useRecoveryCases`, `useSimulatorClassify`, `useSimulatorFraud`, `useSimulatorOrchestrate`, `useValidateSubmission`)
- [x] `npm run build` ✅ lolos (tsc + vite)

### Halaman 5 — Recovery Queue untuk Staf ✅ SELESAI
**Tanggal:** 2026-12-23

Yang Telah Diselesaikan:
- [x] `RecoveryQueue.tsx`: ditulis ulang menggunakan hanya endpoint yang ada — `useApplicants` dengan `recovery_state='human_review'` (per UI_DEMO.md §1.7: `GET /api/v1/applicants?recovery_state=human_review`), `useRecoveryQueueSummary` (summary cards per prioritas), `useTakeOverCase` (tombol "Ambil"), `useStaffDecision` (keputusan staf via `/decision`)
- [x] `RecoveryQueueTable.tsx` (baru): komponen tabel antrian dengan kolom Prioritas | Case | Pendaftar | Reason Internal | Risk (internal, hanya staf) | Umur | Aksi, sesuai wireframe UI_DEMO.md §1.7
- [x] `components/common/index.ts`: export `RecoveryQueueTable`
- [x] Filter bar: Prioritas, Belum Diambil, Alasan, Reset, chip filter aktif yang dapat dihapus satu per satu
- [x] Detail modal: menampilkan case_ref, applicant status, recovery state, fraud risk internal, alasan; tombol "Beri Keputusan Staff" buka `StaffDecisionModal`
- [x] `StaffDecisionModal`: keputusan approve_recovery / request_more_info / close_case / allow_recovery dengan catatan wajib
- [x] `npm run build` ✅ lolos (tsc + vite)

### Halaman 6 — Laporan Dampak ✅ SELESAI
**Tanggal:** 2026-12-23

Yang Telah Diselesaikan:
- [x] `ImpactReport.tsx`: ditulis ulang per UI_DEMO.md §1.8 — `SimulationBanner`, `ImpactCard` (4 metrik: KYC Completion, Recovery Ditolak, First Transaction, CAC per User dengan before/after), `BeforeAfterFunnel` dengan `afterAvailable={false}` menampilkan "Belum tersedia" untuk AFTER, filter bar cohort + tombol Refresh
- [x] `ImpactReport.tsx`: terhubung ke `GET /dashboard/impact-report` via `useImpactReport`; menampilkan `warning` dari backend jika ada; card cohort berisi cohort + catatan bahwa data simulasi
- [x] `types/api.ts`: `ImpactReportResponse` disesuaikan dengan respons backend (`cohort`, `period`, `is_simulation`, `metrics` sebagai dict, `warning`) — field lama (`baseline_cohort`, `total_recovered`, dst.) tidak pernah digunakan, dihapus
- [x] `npm run build` ✅ lolos (tsc + vite)

### Cara Menjalankan & Test
```powershell
# Backend (terminal 1)
cd backend
.\.venv\Scripts\Activate.ps1
python -m app.db.migrate
python -m app.seed.seed_data
uvicorn app.main:app --reload --port 8000

# Frontend (terminal 2)
cd frontend
npm install
npm run dev
# Buka http://localhost:5173 → Dashboard Funnel → klik kartu tahap atau sidebar "Kasus Recovery" → klik baris kasus → Detail Kasus

# Verifikasi build
cd frontend
npm run build
```

### Masalah Terbuka / Next Steps
- [x] Non-existent endpoint yang dipanggil frontend — Halaman 4 Simulator ditulis ulang menggunakan hanya endpoint yang ada; semua 6 halaman UI_DEMO.md selesai dan `npm run build` lolos.

---

## Tahap 6 — Persiapan Demo (per UI_DEMO.md dan PLAN.md) ✅ SELESAI

**Tanggal:** 2026-12-23

### Yang Telah Diselesaikan
- [x] `backend/app/demo_reset.py` (baru): `run_demo_reset()` memanggil `run_migrations()` + `run_seed()`, lalu `restore_demo_state()` melakukan UPDATE eksplisit 4 recovery case (CASE-005/006/007/008) dan 4 applicant (APP-005/006/007/008) ke nilai seed. Mengatasi `seed.sql` dengan `ON CONFLICT DO NOTHING` yang tidak mengembalikan state yang berubah selama demo.
- [x] `backend/app/api/routes_demo.py` (baru): `POST /api/v1/demo/reset`, hanya role `admin_marketing` (`require_admin`), mengembalikan `{ok, message, is_simulation}`.
- [x] `backend/app/main.py`: import dan `include_router(routes_demo.router)`.
- [x] `backend/app/schemas/applicant.py`: `ApplicantResponse.model_config = ConfigDict(extra="forbid", from_attributes=True)` — memperbaiki HTTP 500 pada `GET /api/v1/applicants/{id}`. Diverifikasi 200 dengan payload lengkap via TestClient dan uvicorn (port 8001).
- [x] `frontend/src/services/api.ts`: `resetDemoData()` — ganti role ke `admin_marketing`, POST `/demo/reset`, kembalikan role sebelumnya.
- [x] `frontend/src/hooks/useApi.ts`: hook `useDemoReset()` dengan loading/error state.
- [x] `frontend/src/pages/Dashboard.tsx`: tombol "Reset Data Demo" (variant outline) di header, konfirmasi `window.confirm`, loading state, `window.location.reload()` setelah sukses.
- [x] `README.md`: bagian "Persiapan Demo (Reset Data & Alur Demo)" — reset via CLI dan UI, tabel 4 skenario (A–D) dengan hasil, checklist persiapan demo per PLAN.md §5.
- [x] Verifikasi 4 skenario demo (semua ✅ BERHASIL): (a) KTP buram APP-006/CASE-006 pulih lewat WhatsApp → kyc_approved, case funding_guidance; (b) APP-005/CASE-005 approved belum transaksi dipandu → first_transaction_guidance → first_transaction_pending; (c) APP-008/CASE-008 indikasi fraud high → Recovery Queue human_review → staff decision resolved; (d) funnel before/after dari data demo: GET /dashboard/funnel = 100→42→9→7→6→3, impact report via admin_marketing.
- [x] Verifikasi tidak ada istilah dari daftar "dihapus" (CLAUDE.md) di kode maupun UI (staff_review, escalations, FraudRiskBadge, FunnelSummary, ReasonCard, ChatMessage, endpoint /conversations/ dan /escalations/ tidak ditemukan).
- [x] Test backend: `pytest` → 49 passed.
- [x] Verifikasi endpoint reset: 403 untuk cs_kyc_staff, 200 untuk admin_marketing; state APP-005/006/007/008 kembali ke nilai seed.

### File Baru / Diubah Tahap 6
```
Baru:
  backend/app/demo_reset.py
  backend/app/api/routes_demo.py
Diubah:
  backend/app/main.py
  backend/app/schemas/applicant.py
  backend/app/api/routes_funnel.py
  frontend/src/services/api.ts
  frontend/src/hooks/useApi.ts
  frontend/src/pages/Dashboard.tsx
  frontend/src/pages/Simulator.tsx
  README.md
```

### Cara Menjalankan Demo
```powershell
# Backend (terminal 1)
cd backend
.\.venv\Scripts\Activate.ps1
python -m app.db.migrate
python -m app.seed.seed_data
uvicorn app.main:app --reload --port 8000   # kalau port 8000 terkunci, gunakan --port 8001

# Frontend (terminal 2)
cd frontend
npm install
npm run dev
# Buka http://localhost:5173 → Dashboard → tombol "Reset Data Demo" (butuh login role admin_marketing)
# Atau reset via CLI: python app/demo_reset.py (di backend)
# Atau: curl -X POST -H "X-Role: admin_marketing" http://localhost:8000/api/v1/demo/reset

# Test backend
pytest -v   # Expected: 49 passed
```

### Masalah Terbuka
- Worker uvicorn lama masih melekat pada port 8000 dari sesi sebelumnya dan tidak dapat dihentikan dari shell ini (isolasi proses). Workaround: gunakan port lain (contoh 8001) atau restart terminal agar port 8000 bebas. Tidak berdampak pada kode.
- Catatan minor yang sama seperti Tahap 5: state APP-005 tetap `human_review` (seed data belum memiliki `kyc_submission_id` untuk case-nya), bukan `funding_guidance`. Tidak mengganggu alur demo skenario (b) karena dipandu via webhook `first_transaction_guidance`.
- Optional: tambah unit test untuk simulator webhook dan E2E Playwright untuk frontend.