# API & Database Design

## SIM Recovery Agent dengan Modul FraudShield

**Perusahaan:** SIMinvest, aplikasi investasi ritel digital milik Sinar Mas Sekuritas  
**Status:** Prototype hackathon  
**Backend:** Python + FastAPI  
**Database:** PostgreSQL  
**Kanal demo:** WhatsApp Simulator dengan chat UI dan webhook tiruan  
**Data:** Semua data, skor, threshold, dan hasil dampak pada dokumen ini adalah data dummy atau simulasi/asumsi.

Dokumen ini mendefinisikan persistence dan kontrak API tingkat prototype untuk alur:

```text
funnel event → klasifikasi KYC → FraudShield → recovery/eskalasi
→ pesan WhatsApp Simulator → unggah ulang → validasi ulang
→ KYC approved → panduan pendanaan/transaksi pertama
```

Dokumen ini konsisten dengan [PRD.md](PRD.md), [ARCHITECTURE.md](ARCHITECTURE.md), dan [DETECTION.md](DETECTION.md).

### Glossary Status Kanonik

| Istilah | Makna kanonik |
|---|---|
| `kyc_approved` | Funnel event/status pada `applicants`, bukan `recovery_cases.state`. |
| `funding_guidance` | State recovery setelah applicant menerima event/status `kyc_approved`. |
| `needs_more_information` | Classification internal ketika data belum cukup. |
| `needs_human_review` | Nilai kanonik `next_action` dari classifier atau FraudShield untuk routing ke staf. |
| `human_review` | Hanya nilai `recovery_cases.state` setelah case diarahkan ke Recovery Queue/staf. |
| `fraud_trigger_code` | Kode sinyal FraudShield; bukan `reason_code`. |
| Eskalasi | `recovery_cases.state='human_review'` + `recovery_actions` + `audit_logs`; tidak ada tabel khusus eskalasi. |

## 1. Desain Database PostgreSQL

### 1.1 Prinsip Skema

- `users` dipertahankan sebagai tabel aktor dan role dummy.
- `applicants` menjadi entitas utama pendaftar; satu applicant dapat memiliki banyak submission, event, pesan, dan recovery case.
- `funnel_events` adalah sumber perhitungan funnel; metrik tidak dihitung hanya dari status terakhir.
- `kyc_submissions` menyimpan attempt KYC dan hasil validasi simulasi.
- `fraud_checks` menyimpan assessment FraudShield terpisah dari klasifikasi alasan KYC.
- `recovery_cases` menjadi state machine yang dikelola Recovery Orchestrator.
- `whatsapp_messages` menyimpan pesan inbound/outbound untuk WhatsApp Simulator maupun adapter kanal di masa depan.
- `consents` menyimpan status opt-in/opt-out simulasi.
- `audit_logs` menyimpan jejak perubahan dan aksi penting.
- File KTP/selfie nyata tidak disimpan. `file_ref` hanya menunjuk ke file dummy atau referensi simulasi.

### 1.2 Relasi Utama

```text
users 1──0..1 applicants
users 1──N audit_logs
applicants 1──N kyc_submissions
applicants 1──N funnel_events
applicants 1──N recovery_cases
applicants 1──N whatsapp_conversations 1──N whatsapp_messages
applicants 1──N consents
recovery_cases 1──N fraud_checks
recovery_cases 1──N audit_logs
recovery_cases 1──N recovery_actions
kyc_submissions 1──N fraud_checks
```

### 1.3 Tabel `users`

Tabel ini dipertahankan dari versi lama sebagai aktor prototype dan role dummy.

| Kolom | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | `UUID` | PK | ID aktor. |
| `name` | `VARCHAR(120)` | NOT NULL | Nama dummy. |
| `email` | `VARCHAR(255)` | UNIQUE, NOT NULL | Email dummy; gunakan domain `.test`. |
| `role` | `VARCHAR(32)` | NOT NULL | `investment_user`, `cs_kyc_staff`, atau `admin_marketing`. |
| `status` | `VARCHAR(16)` | NOT NULL | `active` atau `inactive`. |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Waktu pembuatan. |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | Waktu perubahan. |

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    role VARCHAR(32) NOT NULL CHECK (
        role IN ('investment_user', 'cs_kyc_staff', 'admin_marketing')
    ),
    status VARCHAR(16) NOT NULL DEFAULT 'active' CHECK (
        status IN ('active', 'inactive')
    ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 1.4 Tabel `applicants`

Menyimpan profil minimum pendaftar dan status terakhir untuk kebutuhan query cepat. Status funnel yang menjadi metrik tetap dibaca dari `funnel_events`.

| Kolom | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | `UUID` | PK | ID pendaftar. |
| `user_id` | `UUID` | FK `users.id`, UNIQUE, NULLABLE | Akun user dummy bila sudah tersedia. |
| `external_ref` | `VARCHAR(64)` | UNIQUE, NOT NULL | ID simulasi yang aman ditampilkan. |
| `first_name` | `VARCHAR(80)` | NOT NULL | Nama depan dummy. |
| `phone_masked` | `VARCHAR(32)` | NULLABLE | Nomor tersamarkan untuk UI. |
| `cohort_label` | `VARCHAR(32)` | NOT NULL | Contoh: `simulation`. |
| `status` | `VARCHAR(40)` | NOT NULL | Status recovery/KYC terakhir. |
| `device_ref` | `VARCHAR(80)` | NULLABLE | Referensi perangkat simulasi, bukan fingerprint produksi. |
| `is_simulation` | `BOOLEAN` | NOT NULL | Harus `TRUE` pada prototype. |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Waktu applicant dibuat. |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | Waktu perubahan. |

```sql
CREATE TABLE applicants (
    id UUID PRIMARY KEY,
    user_id UUID UNIQUE REFERENCES users(id) ON DELETE SET NULL,
    external_ref VARCHAR(64) UNIQUE NOT NULL,
    first_name VARCHAR(80) NOT NULL,
    phone_masked VARCHAR(32),
    cohort_label VARCHAR(32) NOT NULL DEFAULT 'simulation',
    status VARCHAR(40) NOT NULL CHECK (status IN (
        'installed',
        'homepage_viewed',
        'kyc_started',
        'kyc_stuck',
        'kyc_rejected',
        'kyc_approved',
        'funding_started',
        'first_transaction_pending',
        'first_transaction_completed',
        'resolved',
        'opted_out'
    )),
    device_ref VARCHAR(80),
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_applicants_status ON applicants(status);
CREATE INDEX idx_applicants_cohort ON applicants(cohort_label);
```

### 1.5 Tabel `kyc_submissions`

Menyimpan setiap attempt KYC atau resubmission. Data file hanya berupa referensi dummy.

| Kolom | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | `UUID` | PK | ID submission. |
| `applicant_id` | `UUID` | FK `applicants.id`, NOT NULL | Pendaftar. |
| `attempt_no` | `INTEGER` | NOT NULL, `>= 1` | Nomor attempt. |
| `status` | `VARCHAR(24)` | NOT NULL | `started`, `submitted`, `approved`, `rejected`, `needs_review`. |
| `reason_code` | `VARCHAR(48)` | NULLABLE | Kode dari `DETECTION.md`. |
| `document_type` | `VARCHAR(24)` | NULLABLE | `ktp`, `selfie`, `npwp`, `bank_info`, atau `combined`. |
| `file_ref` | `VARCHAR(255)` | NULLABLE | Path/reference file dummy. |
| `validation_summary` | `JSONB` | NOT NULL | Ringkasan hasil validasi tanpa data sensitif. |
| `submitted_at` | `TIMESTAMPTZ` | NULLABLE | Waktu submit. |
| `validated_at` | `TIMESTAMPTZ` | NULLABLE | Waktu validasi simulasi. |
| `is_simulation` | `BOOLEAN` | NOT NULL | Penanda data dummy. |

```sql
CREATE TABLE kyc_submissions (
    id UUID PRIMARY KEY,
    applicant_id UUID NOT NULL REFERENCES applicants(id) ON DELETE CASCADE,
    attempt_no INTEGER NOT NULL CHECK (attempt_no >= 1),
    status VARCHAR(24) NOT NULL CHECK (status IN (
        'started', 'submitted', 'approved', 'rejected', 'needs_review'
    )),
    reason_code VARCHAR(48) CHECK (reason_code IS NULL OR reason_code IN (
        'KTP_BLURRY', 'SELFIE_BLURRY', 'NPWP_MISMATCH',
        'BANK_INFO_MISMATCH', 'KYC_STUCK',
        'APPROVED_NO_FUNDING', 'FUNDED_NO_FIRST_TRANSACTION'
    )),
    document_type VARCHAR(24) CHECK (
        document_type IN ('ktp', 'selfie', 'npwp', 'bank_info', 'combined')
    ),
    file_ref VARCHAR(255),
    validation_summary JSONB NOT NULL DEFAULT '{}'::jsonb,
    submitted_at TIMESTAMPTZ,
    validated_at TIMESTAMPTZ,
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (applicant_id, attempt_no)
);

CREATE INDEX idx_kyc_submissions_applicant
    ON kyc_submissions(applicant_id, created_at DESC);
CREATE INDEX idx_kyc_submissions_reason
    ON kyc_submissions(reason_code);
```

### 1.6 Tabel `funnel_events`

Sumber utama untuk menghitung funnel brief dan metrik recovery.

| Kolom | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | `UUID` | PK | ID event. |
| `applicant_id` | `UUID` | FK `applicants.id`, NOT NULL | Pendaftar. |
| `event_name` | `VARCHAR(48)` | NOT NULL | Nama event funnel. |
| `event_at` | `TIMESTAMPTZ` | NOT NULL | Waktu event. |
| `source` | `VARCHAR(48)` | NOT NULL | `seed`, `simulator`, `api`, atau `staff`. |
| `metadata` | `JSONB` | NOT NULL | Metadata non-sensitif. |
| `cohort_label` | `VARCHAR(32)` | NOT NULL | Label cohort. |
| `idempotency_key` | `VARCHAR(120)` | UNIQUE, NOT NULL | Mencegah event duplikat. |
| `is_simulation` | `BOOLEAN` | NOT NULL | Penanda data dummy. |

```sql
CREATE TABLE funnel_events (
    id UUID PRIMARY KEY,
    applicant_id UUID NOT NULL REFERENCES applicants(id) ON DELETE CASCADE,
    event_name VARCHAR(48) NOT NULL CHECK (event_name IN (
        'install',
        'homepage_viewed',
        'kyc_started',
        'kyc_step_completed',
        'kyc_completed',
        'kyc_rejected',
        'kyc_resubmitted',
        'kyc_approved',
        'recovery_started',
        'funding_started',
        'funding_completed',
        'first_transaction_pending',
        'first_transaction_completed',
        'human_review_started',
        'recovery_resolved',
        'opted_out'
    )),
    event_at TIMESTAMPTZ NOT NULL,
    source VARCHAR(48) NOT NULL CHECK (source IN (
        'seed', 'simulator', 'api', 'staff'
    )),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    cohort_label VARCHAR(32) NOT NULL DEFAULT 'simulation',
    idempotency_key VARCHAR(120) UNIQUE NOT NULL,
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX idx_funnel_events_name_time
    ON funnel_events(event_name, event_at);
CREATE INDEX idx_funnel_events_applicant_time
    ON funnel_events(applicant_id, event_at);
```

### 1.7 Tabel `recovery_cases`

State machine yang menjadi pusat orkestrasi recovery.

| Kolom | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | `UUID` | PK | ID case. |
| `case_ref` | `VARCHAR(32)` | UNIQUE, NOT NULL | ID tampilan, format `CASE-001`. |
| `applicant_id` | `UUID` | FK `applicants.id`, NOT NULL | Pendaftar terkait. |
| `kyc_submission_id` | `UUID` | FK `kyc_submissions.id`, NULLABLE | Submission yang memicu case. |
| `reason_code` | `VARCHAR(48)` | NOT NULL | Alasan recovery. |
| `state` | `VARCHAR(40)` | NOT NULL | State sesuai `ARCHITECTURE.md`. |
| `priority` | `VARCHAR(8)` | NOT NULL | `P0` sampai `P3`, simulasi. |
| `next_action` | `VARCHAR(64)` | NULLABLE | Action yang boleh dilakukan. |
| `recovery_score` | `SMALLINT` | NULLABLE | 0–100, simulasi. |
| `fraud_risk` | `VARCHAR(8)` | NULLABLE | `low`, `medium`, `high`, internal. |
| `assigned_to_user_id` | `UUID` | FK `users.id`, NULLABLE | Staf yang mengambil alih. |
| `retry_count` | `INTEGER` | NOT NULL | Jumlah retry pesan/action. |
| `opened_at` | `TIMESTAMPTZ` | NOT NULL | Waktu case dibuat. |
| `resolved_at` | `TIMESTAMPTZ` | NULLABLE | Waktu selesai. |
| `is_simulation` | `BOOLEAN` | NOT NULL | Penanda data dummy. |

```sql
CREATE TABLE recovery_cases (
    id UUID PRIMARY KEY,
    case_ref VARCHAR(32) UNIQUE NOT NULL CHECK (case_ref ~ '^CASE-[0-9]{3,}$'),
    applicant_id UUID NOT NULL REFERENCES applicants(id) ON DELETE CASCADE,
    kyc_submission_id UUID REFERENCES kyc_submissions(id) ON DELETE SET NULL,
    reason_code VARCHAR(48) NOT NULL CHECK (reason_code IN (
        'KTP_BLURRY', 'SELFIE_BLURRY', 'NPWP_MISMATCH',
        'BANK_INFO_MISMATCH', 'KYC_STUCK',
        'APPROVED_NO_FUNDING', 'FUNDED_NO_FIRST_TRANSACTION'
    )),
    state VARCHAR(40) NOT NULL CHECK (state IN (
        'detected',
        'agent_contacted',
        'guided_resubmission',
        'awaiting_resubmission',
        'revalidation_pending',
        'funding_guidance',
        'first_transaction_pending',
        'human_review',
        'resolved',
        'opted_out'
    )),
    priority VARCHAR(8) NOT NULL DEFAULT 'P3' CHECK (
        priority IN ('P0', 'P1', 'P2', 'P3')
    ),
    next_action VARCHAR(64) CHECK (next_action IS NULL OR next_action IN (
        'resubmit_document', 'funding_guidance',
        'first_transaction_guidance', 'needs_human_review',
        'request_human', 'opt_out', 'validate_resubmission'
    )),
    recovery_score SMALLINT CHECK (recovery_score BETWEEN 0 AND 100),
    fraud_risk VARCHAR(8) CHECK (fraud_risk IN ('low', 'medium', 'high')),
    assigned_to_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    retry_count INTEGER NOT NULL DEFAULT 0 CHECK (retry_count >= 0),
    opened_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ,
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX idx_recovery_cases_queue
    ON recovery_cases(state, priority, opened_at);
CREATE INDEX idx_recovery_cases_applicant
    ON recovery_cases(applicant_id, opened_at DESC);
```

### 1.8 Tabel `whatsapp_conversations`

Satu percakapan simulator dapat memiliki banyak pesan.

```sql
CREATE TABLE whatsapp_conversations (
    id UUID PRIMARY KEY,
    applicant_id UUID NOT NULL REFERENCES applicants(id) ON DELETE CASCADE,
    recovery_case_id UUID REFERENCES recovery_cases(id) ON DELETE SET NULL,
    channel VARCHAR(32) NOT NULL DEFAULT 'whatsapp_simulator' CHECK (
        channel IN ('whatsapp_simulator', 'whatsapp_business_assumption')
    ),
    status VARCHAR(16) NOT NULL DEFAULT 'open' CHECK (
        status IN ('open', 'paused', 'closed', 'opted_out')
    ),
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    closed_at TIMESTAMPTZ,
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX idx_conversations_applicant
    ON whatsapp_conversations(applicant_id, started_at DESC);
```

### 1.9 Tabel `whatsapp_messages`

Menyimpan pesan masuk/keluar. `content` tidak boleh berisi rahasia atau data identitas lengkap pada prototype.

| Kolom | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | `UUID` | PK | ID message. |
| `conversation_id` | `UUID` | FK, NOT NULL | Percakapan. |
| `applicant_id` | `UUID` | FK, NOT NULL | Denormalisasi untuk query terkontrol. |
| `direction` | `VARCHAR(8)` | NOT NULL | `inbound` atau `outbound`. |
| `sender_type` | `VARCHAR(16)` | NOT NULL | `applicant`, `agent`, `staff`, atau `system`. |
| `message_type` | `VARCHAR(24)` | NOT NULL | `text`, `button`, `document_ref`, `system_event`. |
| `content` | `TEXT` | NOT NULL | Isi aman/terbatas. |
| `action_key` | `VARCHAR(48)` | NULLABLE | Action tombol simulator. |
| `template_key` | `VARCHAR(64)` | NULLABLE | Template fallback atau AI output. |
| `delivery_status` | `VARCHAR(16)` | NOT NULL | Status delivery simulasi. |
| `idempotency_key` | `VARCHAR(120)` | UNIQUE | Dedup outbound/inbound. |
| `sent_at` | `TIMESTAMPTZ` | NOT NULL | Waktu pesan. |
| `is_simulation` | `BOOLEAN` | NOT NULL | Penanda data dummy. |

```sql
CREATE TABLE whatsapp_messages (
    id UUID PRIMARY KEY,
    conversation_id UUID NOT NULL REFERENCES whatsapp_conversations(id) ON DELETE CASCADE,
    applicant_id UUID NOT NULL REFERENCES applicants(id) ON DELETE CASCADE,
    direction VARCHAR(8) NOT NULL CHECK (direction IN ('inbound', 'outbound')),
    sender_type VARCHAR(16) NOT NULL CHECK (
        sender_type IN ('applicant', 'agent', 'staff', 'system')
    ),
    message_type VARCHAR(24) NOT NULL CHECK (
        message_type IN ('text', 'button', 'document_ref', 'system_event')
    ),
    content TEXT NOT NULL,
    action_key VARCHAR(48),
    template_key VARCHAR(64),
    delivery_status VARCHAR(16) NOT NULL DEFAULT 'simulated' CHECK (
        delivery_status IN ('queued', 'sent', 'delivered', 'failed', 'simulated')
    ),
    idempotency_key VARCHAR(120) UNIQUE,
    sent_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX idx_messages_conversation_time
    ON whatsapp_messages(conversation_id, sent_at);
```

### 1.10 Tabel `consents`

Menyimpan status consent simulasi untuk mengontrol kontak. Ini bukan mekanisme consent produksi.

`consents` menyimpan status terakhir per `applicant_id` dan `consent_type`; constraint `UNIQUE` tetap dipertahankan. Histori perubahan opt-in/opt-out dicatat di `audit_logs`.

```sql
CREATE TABLE consents (
    id UUID PRIMARY KEY,
    applicant_id UUID NOT NULL REFERENCES applicants(id) ON DELETE CASCADE,
    consent_type VARCHAR(32) NOT NULL CHECK (
        consent_type IN ('recovery_message', 'whatsapp_contact', 'data_processing_simulation')
    ),
    status VARCHAR(16) NOT NULL CHECK (
        status IN ('opt_in', 'opt_out', 'unknown')
    ),
    source VARCHAR(32) NOT NULL CHECK (
        source IN ('simulator', 'seed', 'staff', 'api')
    ),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE,
    UNIQUE (applicant_id, consent_type)
);
```

### 1.11 Tabel `fraud_checks`

Assessment FraudShield terpisah dari reason classifier. Label internal tidak dikirim ke pengguna.

```sql
CREATE TABLE fraud_checks (
    id UUID PRIMARY KEY,
    applicant_id UUID NOT NULL REFERENCES applicants(id) ON DELETE CASCADE,
    recovery_case_id UUID REFERENCES recovery_cases(id) ON DELETE SET NULL,
    kyc_submission_id UUID REFERENCES kyc_submissions(id) ON DELETE SET NULL,
    classification VARCHAR(48) NOT NULL CHECK (classification IN (
        'correctable_data_issue',
        'possible_identity_fraud_indicator',
        'needs_more_information'
    )),
    fraud_trigger_code VARCHAR(64) CHECK (fraud_trigger_code IS NULL OR fraud_trigger_code IN (
        'IDENTITY_FIELDS_INCONSISTENT',
        'MANY_APPLICANTS_ONE_DEVICE',
        'REPEATED_RESUBMISSION_FAILURE',
        'DOCUMENT_FIELDS_CHANGE_REPEATEDLY',
        'KYC_RESULT_CONFLICT',
        'UNUSUAL_RECOVERY_PATTERN'
    )),
    fraud_risk VARCHAR(8) NOT NULL CHECK (fraud_risk IN ('low', 'medium', 'high')),
    next_action VARCHAR(64) NOT NULL CHECK (next_action IN (
        'automatic_recovery', 'needs_human_review', 'request_human'
    )),
    signals JSONB NOT NULL DEFAULT '[]'::jsonb,
    rule_version VARCHAR(32) NOT NULL,
    model_name VARCHAR(80),
    model_version VARCHAR(32),
    feature_version VARCHAR(32),
    checked_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX idx_fraud_checks_applicant_time
    ON fraud_checks(applicant_id, checked_at DESC);
CREATE INDEX idx_fraud_checks_risk
    ON fraud_checks(fraud_risk, checked_at DESC);
```

### 1.12 Tabel `recovery_actions`

Menyimpan action terstruktur agar perubahan state dan pesan dapat ditelusuri.

```sql
CREATE TABLE recovery_actions (
    id UUID PRIMARY KEY,
    recovery_case_id UUID NOT NULL REFERENCES recovery_cases(id) ON DELETE CASCADE,
    actor_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    action_type VARCHAR(48) NOT NULL CHECK (action_type IN (
        'start_recovery',
        'send_agent_message',
        'request_resubmission',
        'validate_resubmission',
        'take_over',
        'request_more_information',
        'resolve_case',
        'opt_out'
    )),
    from_state VARCHAR(40),
    to_state VARCHAR(40),
    note TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX idx_recovery_actions_case_time
    ON recovery_actions(recovery_case_id, created_at);
```

### 1.13 Tabel `audit_logs`

Tabel ini dipertahankan dari versi lama. Audit log tidak boleh diubah melalui alur UI biasa.

```sql
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY,
    actor_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    applicant_id UUID REFERENCES applicants(id) ON DELETE SET NULL,
    recovery_case_id UUID REFERENCES recovery_cases(id) ON DELETE SET NULL,
    action VARCHAR(64) NOT NULL,
    from_state VARCHAR(40),
    to_state VARCHAR(40),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX idx_audit_logs_case_time
    ON audit_logs(recovery_case_id, created_at DESC);
CREATE INDEX idx_audit_logs_applicant_time
    ON audit_logs(applicant_id, created_at DESC);
```

### 1.14 Urutan Migrasi

```text
users
  → applicants
  → kyc_submissions
  → funnel_events
  → recovery_cases
  → whatsapp_conversations
  → whatsapp_messages
  → consents
  → fraud_checks
  → recovery_actions
  → audit_logs
```

### 1.15 Query Metrik Funnel

Query berikut menghitung distinct applicant per event dari cohort simulasi. Pembilang dan pembagi harus ditampilkan oleh API.

```sql
SELECT
    COUNT(DISTINCT applicant_id) FILTER (WHERE event_name = 'install')
        AS installs,
    COUNT(DISTINCT applicant_id) FILTER (WHERE event_name = 'homepage_viewed')
        AS homepage_viewers,
    COUNT(DISTINCT applicant_id) FILTER (WHERE event_name = 'kyc_started')
        AS kyc_started,
    COUNT(DISTINCT applicant_id) FILTER (WHERE event_name = 'kyc_completed')
        AS kyc_completed,
    COUNT(DISTINCT applicant_id) FILTER (WHERE event_name = 'kyc_approved')
        AS kyc_approved,
    COUNT(DISTINCT applicant_id)
        FILTER (WHERE event_name = 'first_transaction_completed')
        AS first_transaction_completed
FROM funnel_events
WHERE cohort_label = 'simulation'
  AND is_simulation = TRUE;
```

## 2. ERD (Mermaid)

```mermaid
erDiagram
    USERS ||--o| APPLICANTS : "may represent"
    USERS ||--o{ AUDIT_LOGS : creates
    USERS ||--o{ RECOVERY_CASES : assigned_to
    USERS ||--o{ RECOVERY_ACTIONS : performs

    APPLICANTS ||--o{ KYC_SUBMISSIONS : submits
    APPLICANTS ||--o{ FUNNEL_EVENTS : generates
    APPLICANTS ||--o{ RECOVERY_CASES : owns
    APPLICANTS ||--o{ WHATSAPP_CONVERSATIONS : has
    APPLICANTS ||--o{ WHATSAPP_MESSAGES : sends_or_receives
    APPLICANTS ||--o{ CONSENTS : gives
    APPLICANTS ||--o{ FRAUD_CHECKS : assessed
    APPLICANTS ||--o{ AUDIT_LOGS : referenced

    KYC_SUBMISSIONS ||--o{ FRAUD_CHECKS : informs
    KYC_SUBMISSIONS ||--o{ RECOVERY_CASES : triggers
    RECOVERY_CASES ||--o{ FRAUD_CHECKS : assessed_for
    RECOVERY_CASES ||--o{ WHATSAPP_CONVERSATIONS : discussed_in
    RECOVERY_CASES ||--o{ RECOVERY_ACTIONS : contains
    RECOVERY_CASES ||--o{ AUDIT_LOGS : changes
    WHATSAPP_CONVERSATIONS ||--o{ WHATSAPP_MESSAGES : contains

    USERS {
        uuid id PK
        varchar name
        varchar email UK
        varchar role
        varchar status
    }
    APPLICANTS {
        uuid id PK
        uuid user_id FK
        varchar external_ref UK
        varchar first_name
        varchar cohort_label
        varchar status
        boolean is_simulation
    }
    KYC_SUBMISSIONS {
        uuid id PK
        uuid applicant_id FK
        int attempt_no
        varchar status
        varchar reason_code
        jsonb validation_summary
    }
    FUNNEL_EVENTS {
        uuid id PK
        uuid applicant_id FK
        varchar event_name
        timestamptz event_at
        varchar idempotency_key UK
    }
    RECOVERY_CASES {
        uuid id PK
        varchar case_ref UK
        uuid applicant_id FK
        varchar reason_code
        varchar state
        varchar priority
        varchar next_action
        smallint recovery_score
        varchar fraud_risk
    }
    WHATSAPP_CONVERSATIONS {
        uuid id PK
        uuid applicant_id FK
        uuid recovery_case_id FK
        varchar channel
        varchar status
    }
    WHATSAPP_MESSAGES {
        uuid id PK
        uuid conversation_id FK
        uuid applicant_id FK
        varchar direction
        varchar sender_type
        text content
        varchar action_key
    }
    CONSENTS {
        uuid id PK
        uuid applicant_id FK
        varchar consent_type
        varchar status
    }
    FRAUD_CHECKS {
        uuid id PK
        uuid applicant_id FK
        uuid recovery_case_id FK
        varchar classification
        varchar fraud_trigger_code
        varchar fraud_risk
        varchar next_action
        jsonb signals
    }
    RECOVERY_ACTIONS {
        uuid id PK
        uuid recovery_case_id FK
        uuid actor_user_id FK
        varchar action_type
        varchar from_state
        varchar to_state
    }
    AUDIT_LOGS {
        uuid id PK
        uuid actor_user_id FK
        uuid applicant_id FK
        uuid recovery_case_id FK
        varchar action
        jsonb metadata
    }
```

## 3. Desain API FastAPI

### 3.1 Konvensi API

- Base path: `/api/v1`.
- Request/response menggunakan JSON kecuali endpoint SSE.
- Semua response prototype memiliki `is_simulation: true` atau field setara.
- Timestamp menggunakan ISO-8601 dengan timezone.
- Semua webhook dan action memiliki idempotency key.
- Pendaftar hanya dapat melihat data dan percakapan miliknya sendiri.
- Staf CS/KYC dapat melihat queue dan detail case; admin/marketing dapat melihat dashboard dan laporan.
- Label `fraud_risk` dan sinyal internal tidak dikirim ke pendaftar.
- Validasi bentuk dilakukan Pydantic; ownership, role, dan transisi state dilakukan service layer.

### 3.2 Daftar Endpoint

| Method | Endpoint | Role | Tujuan |
|---|---|---|---|
| `POST` | `/api/v1/simulator/webhook` | Simulator/internal | Menerima pesan atau aksi WhatsApp tiruan. |
| `GET` | `/api/v1/applicants` | Staf, admin | Daftar pendaftar dengan filter `status`, `reason_code`, `priority`, `fraud_risk`, dan `recovery_state`. |
| `GET` | `/api/v1/recovery-cases/{case_id}` | Pendaftar terkait, staf, admin | Detail case, KYC, FraudShield internal sesuai role, dan conversation. |
| `POST` | `/api/v1/recovery-cases/{case_id}/messages` | Agent/staf | Mengirim pesan agen atau staf. |
| `POST` | `/api/v1/applicants/{applicant_id}/kyc/resubmissions` | Pendaftar/simulator | Submit unggahan ulang dummy. |
| `POST` | `/api/v1/kyc/submissions/{submission_id}/validate` | Service/staf | Menjalankan atau mencatat hasil validasi ulang simulasi. |
| `POST` | `/api/v1/recovery-cases/{case_id}/escalate` | Agent/pendaftar/staf | Membuat atau memperbarui eskalasi ke staf. |
| `POST` | `/api/v1/recovery-cases/{case_id}/decision` | Staf CS/KYC, admin | Menyimpan keputusan staf. |
| `GET` | `/api/v1/dashboard/funnel` | Staf, admin | Mengambil metrik funnel simulasi. |
| `GET` | `/api/v1/reports/impact` | Admin/marketing, staf | Mengambil laporan recovery dan dampak deskriptif. |
| `GET` | `/api/v1/events/stream` | Sesuai role | SSE untuk perubahan case/message/dashboard. |

### 3.3 Webhook Pesan WhatsApp Simulator

**Request — `POST /api/v1/simulator/webhook`**

```json
{
  "event_id": "SIM-EVENT-0008",
  "idempotency_key": "sim-msg-APP-008-001",
  "channel": "whatsapp_simulator",
  "event_type": "button_clicked",
  "conversation_id": "5b7b2d5d-006e-4d86-9a1c-000000000008",
  "applicant_id": "9f8a7b6c-5d4e-4f3a-9b8c-000000000008",
  "payload": {
    "action_key": "request_human"
  },
  "occurred_at": "2026-01-15T10:30:00+07:00",
  "is_simulation": true
}
```

**Response — `202 Accepted`**

```json
{
  "event_id": "SIM-EVENT-0008",
  "accepted": true,
  "case_id": "6a6b6c6d-7e7f-4a4b-8c8d-000000000008",
  "case_state": "human_review",
  "next_action": "needs_human_review",
  "is_simulation": true
}
```

Webhook harus idempotent. Request dengan `idempotency_key` yang sama tidak boleh membuat pesan, event, atau eskalasi kedua.

### 3.4 Daftar Pendaftar

**Request — `GET /api/v1/applicants?status=kyc_rejected&reason_code=KTP_BLURRY&priority=P2&fraud_risk=low&recovery_state=guided_resubmission&page=1&page_size=20`**

**Response — `200 OK`**

```json
{
  "items": [
    {
      "applicant_id": "9f8a7b6c-5d4e-4f3a-9b8c-000000000006",
      "case_id": "6a6b6c6d-7e7f-4a4b-8c8d-000000000006",
      "case_ref": "CASE-006",
      "external_ref": "APP-006",
      "first_name": "Raka",
      "status": "kyc_rejected",
      "reason_code": "KTP_BLURRY",
      "recovery_state": "guided_resubmission",
      "priority": "P2",
      "fraud_risk": "low",
      "consent_status": "opt_in",
      "is_simulation": true
    }
  ],
  "page": 1,
  "page_size": 20,
  "total": 1,
  "is_simulation": true
}
```

### 3.5 Detail Kasus Recovery

**Request — `GET /api/v1/recovery-cases/6a6b6c6d-7e7f-4a4b-8c8d-000000000006`**

**Response — `200 OK` untuk staf**

```json
{
  "case": {
    "id": "6a6b6c6d-7e7f-4a4b-8c8d-000000000006",
    "case_ref": "CASE-006",
    "applicant_id": "9f8a7b6c-5d4e-4f3a-9b8c-000000000006",
    "reason_code": "KTP_BLURRY",
    "state": "guided_resubmission",
    "priority": "P2",
    "recovery_score": 84,
    "fraud_risk": "low",
    "next_action": "resubmit_document",
    "is_simulation": true
  },
  "applicant": {
    "external_ref": "APP-006",
    "first_name": "Raka",
    "status": "kyc_rejected"
  },
  "latest_kyc_submission": {
    "reason_code": "KTP_BLURRY",
    "document_type": "ktp",
    "validation_summary": {
      "document_quality": "blurry"
    }
  },
  "fraud_check": {
    "classification": "correctable_data_issue",
    "fraud_trigger_code": null,
    "fraud_risk": "low",
    "signals": [],
    "next_action": "automatic_recovery",
    "is_simulation": true
  },
  "conversation": {
    "id": "7b7c7d7e-8f8f-4a4b-8c8d-000000000006",
    "channel": "whatsapp_simulator",
    "status": "open",
    "is_simulation": true
  },
  "messages": [],
  "audit": [],
  "is_simulation": true
}
```

Untuk pendaftar, field `fraud_check` dan catatan internal staf disembunyikan atau direduksi menjadi status netral.

### 3.6 Kirim Pesan Agen

**Request — `POST /api/v1/recovery-cases/{case_id}/messages`**

```json
{
  "sender_type": "agent",
  "message_type": "text",
  "content": "Foto KTP kamu belum cukup jelas. Silakan unggah ulang melalui halaman resmi SIMinvest.",
  "action_key": "resubmit_document",
  "template_key": "KTP_BLURRY_GUIDANCE",
  "idempotency_key": "outbound-CASE-006-001",
  "is_simulation": true
}
```

**Response — `201 Created`**

```json
{
  "message_id": "7a7b7c7d-8e8f-4a4b-8c8d-000000000006",
  "case_id": "6a6b6c6d-7e7f-4a4b-8c8d-000000000006",
  "delivery_status": "simulated",
  "case_state": "agent_contacted",
  "is_simulation": true
}
```

### 3.7 Submit Unggahan Ulang

**Request — `POST /api/v1/applicants/{applicant_id}/kyc/resubmissions`**

```json
{
  "document_type": "ktp",
  "file_ref": "dummy/APP-006/ktp-clear.jpg",
  "source": "whatsapp_simulator",
  "idempotency_key": "resubmit-APP-006-002",
  "is_simulation": true
}
```

**Response — `201 Created`**

```json
{
  "submission_id": "8a8b8c8d-9e9f-4a4b-8c8d-000000000006",
  "applicant_id": "9f8a7b6c-5d4e-4f3a-9b8c-000000000006",
  "attempt_no": 2,
  "status": "submitted",
  "reason_code": null,
  "next_action": "validate_resubmission",
  "is_simulation": true
}
```

### 3.8 Hasil Validasi Ulang

**Request — `POST /api/v1/kyc/submissions/{submission_id}/validate`**

```json
{
  "validation_result": "passed",
  "validation_summary": {
    "document_quality": "clear",
    "identity_consistency": "consistent"
  },
  "validated_by": "simulation_engine",
  "idempotency_key": "validate-APP-006-002",
  "is_simulation": true
}
```

**Response — `200 OK`**

```json
{
  "submission_id": "8a8b8c8d-9e9f-4a4b-8c8d-000000000006",
  "validation_result": "passed",
  "kyc_status": "kyc_approved",
  "case_state": "funding_guidance",
  "funnel_events_created": ["kyc_resubmitted", "kyc_approved"],
  "next_action": "funding_guidance",
  "is_simulation": true
}
```

`passed` pada contoh ini adalah hasil validasi simulasi dan bukan approval KYC nyata.

### 3.9 Eskalasi ke Staf

**Request — `POST /api/v1/recovery-cases/{case_id}/escalate`**

```json
{
  "reason": "possible_identity_fraud_indicator",
  "priority": "P1",
  "note": "Konflik field identitas dan unggah ulang gagal berulang pada data simulasi.",
  "requested_by": "agent",
  "idempotency_key": "escalate-APP-008-001",
  "is_simulation": true
}
```

**Response — `201 Created`**

```json
{
  "case_id": "6a6b6c6d-7e7f-4a4b-8c8d-000000000008",
  "state": "human_review",
  "priority": "P1",
  "queue": "cs_kyc",
  "user_message_mode": "neutral_review_message",
  "is_simulation": true
}
```

Label internal dan sinyal FraudShield tidak boleh dimasukkan ke `user_message_mode`.

### 3.10 Keputusan Staf

**Request — `POST /api/v1/recovery-cases/{case_id}/decision`**

```json
{
  "staff_user_id": "33333333-3333-3333-3333-333333333333",
  "decision": "request_more_information",
  "note": "Minta klarifikasi melalui alur resmi dan jangan kirim data sensitif melalui chat.",
  "idempotency_key": "decision-APP-008-001",
  "is_simulation": true
}
```

Nilai `decision` prototype: `request_more_information`, `allow_guided_recovery`, atau `resolve_no_recovery`. Keputusan ini adalah keputusan workflow demo, bukan keputusan final produksi.

**Response — `200 OK`**

```json
{
  "case_id": "6a6b6c6d-7e7f-4a4b-8c8d-000000000008",
  "decision": "request_more_information",
  "case_state": "human_review",
  "next_action": "needs_human_review",
  "audit_log_created": true,
  "decided_at": "2026-01-15T11:00:00+07:00",
  "is_simulation": true
}
```

### 3.11 Metrik Funnel

**Request — `GET /api/v1/dashboard/funnel?cohort=simulation`**

**Response — `200 OK`**

```json
{
  "cohort": "simulation",
  "is_simulation": true,
  "stages": [
    {"name": "install", "count": 100, "denominator": null},
    {"name": "homepage_viewed", "count": 42, "denominator": 100, "rate": 0.42},
    {"name": "kyc_started", "count": 9, "denominator": 42, "rate": 0.2143},
    {"name": "kyc_completed", "count": 7, "denominator": 9, "rate": 0.7778},
    {"name": "kyc_approved", "count": 5, "denominator": 7, "rate": 0.7143},
    {"name": "first_transaction_completed", "count": 3, "denominator": 5, "rate": 0.6}
  ],
  "definitions": {
    "rate": "count tahap saat ini dibagi denominator tahap sebelumnya",
    "source": "distinct applicants dari funnel_events"
  }
}
```

Angka pada response mengikuti brief. Rate yang dihitung dari angka tersebut adalah hasil aritmetika funnel simulasi, bukan klaim performa produksi.

### 3.12 Laporan Dampak

**Request — `GET /api/v1/reports/impact?cohort=simulation&from=2026-01-01&to=2026-01-31`**

**Response — `200 OK`**

`recovery_rate_rejected` dihitung dari event tersimpan, bukan nilai hard-coded: numerator adalah distinct applicant dengan `kyc_resubmitted` setelah `kyc_rejected`, sedangkan denominator adalah distinct applicant dengan case recovery untuk pendaftar yang ditolak dan consent yang mengizinkan recovery pada cohort tersebut.

```json
{
  "cohort": "simulation",
  "period": {
    "from": "2026-01-01",
    "to": "2026-01-31"
  },
  "is_simulation": true,
  "metrics": {
    "kyc_completion_rate": {
      "numerator": 7,
      "denominator": 9,
      "value": 0.7778,
      "label": "deskriptif simulasi"
    },
    "recovery_rate_rejected": {
      "numerator": 1,
      "denominator": 2,
      "value": 0.5,
      "label": "dihitung dari event recovery simulasi"
    },
    "first_transaction_rate_approved": {
      "numerator": 3,
      "denominator": 5,
      "value": 0.6,
      "label": "deskriptif simulasi"
    },
    "cac_per_transacting_user": {
      "value_idr": 166667,
      "label": "perhitungan dari brief, bukan hasil eksperimen"
    }
  },
  "warning": "Metrik ini berasal dari data simulasi dan tidak membuktikan dampak produksi."
}
```

### 3.13 SSE Opsional

**Request — `GET /api/v1/events/stream`**

```text
Accept: text/event-stream
```

**Contoh event:**

```text
event: recovery_case_updated
id: 6a6b6c6d-7e7f-4a4b-8c8d-000000000006
data: {"case_id":"6a6b6c6d-7e7f-4a4b-8c8d-000000000006","state":"funding_guidance","is_simulation":true}

event: whatsapp_message_created
id: 7a7b7c7d-8e8f-4a4b-8c8d-000000000006
data: {"case_id":"6a6b6c6d-7e7f-4a4b-8c8d-000000000006","direction":"outbound","is_simulation":true}
```

Jika SSE tidak tersedia, frontend melakukan refresh/polling terhadap endpoint REST. Status final tetap dibaca dari PostgreSQL.

## 4. Skema Pydantic Utama

Contoh berikut menggunakan Pydantic v2 dan dapat ditempatkan di `backend/app/schemas/`. Validasi role, ownership, idempotency, dan state transition tetap dilakukan di service layer.

### 4.1 Enum dan Base Schema

```python
from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SimulationBase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    is_simulation: bool = True


class ApplicantStatus(str, Enum):
    INSTALLED = "installed"
    HOMEPAGE_VIEWED = "homepage_viewed"
    KYC_STARTED = "kyc_started"
    KYC_STUCK = "kyc_stuck"
    KYC_REJECTED = "kyc_rejected"
    KYC_APPROVED = "kyc_approved"
    FUNDING_STARTED = "funding_started"
    FIRST_TRANSACTION_PENDING = "first_transaction_pending"
    FIRST_TRANSACTION_COMPLETED = "first_transaction_completed"
    RESOLVED = "resolved"
    OPTED_OUT = "opted_out"


class RecoveryState(str, Enum):
    DETECTED = "detected"
    AGENT_CONTACTED = "agent_contacted"
    GUIDED_RESUBMISSION = "guided_resubmission"
    AWAITING_RESUBMISSION = "awaiting_resubmission"
    REVALIDATION_PENDING = "revalidation_pending"
    FUNDING_GUIDANCE = "funding_guidance"
    FIRST_TRANSACTION_PENDING = "first_transaction_pending"
    HUMAN_REVIEW = "human_review"
    RESOLVED = "resolved"
    OPTED_OUT = "opted_out"


class FraudRisk(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ReasonCode(str, Enum):
    KTP_BLURRY = "KTP_BLURRY"
    SELFIE_BLURRY = "SELFIE_BLURRY"
    NPWP_MISMATCH = "NPWP_MISMATCH"
    BANK_INFO_MISMATCH = "BANK_INFO_MISMATCH"
    KYC_STUCK = "KYC_STUCK"
    APPROVED_NO_FUNDING = "APPROVED_NO_FUNDING"
    FUNDED_NO_FIRST_TRANSACTION = "FUNDED_NO_FIRST_TRANSACTION"
```

### 4.2 Webhook Simulator

```python
class SimulatorWebhookRequest(SimulationBase):
    event_id: str = Field(min_length=1, max_length=120)
    idempotency_key: str = Field(min_length=1, max_length=120)
    channel: str = "whatsapp_simulator"
    event_type: str = Field(min_length=1, max_length=48)
    conversation_id: UUID
    applicant_id: UUID
    payload: dict
    occurred_at: datetime


class SimulatorWebhookResponse(SimulationBase):
    event_id: str
    accepted: bool
    case_id: UUID | None = None
    case_state: RecoveryState | None = None
    next_action: str | None = None
```

### 4.3 Applicant dan Case

```python
class ApplicantListItem(SimulationBase):
    applicant_id: UUID
    case_id: UUID | None = None
    case_ref: str | None = None
    external_ref: str
    first_name: str
    status: ApplicantStatus
    reason_code: ReasonCode | None = None
    recovery_state: RecoveryState | None = None
    priority: str | None = Field(default=None, pattern=r"^P[0-3]$")
    fraud_risk: FraudRisk | None = None
    consent_status: str | None = None


class ApplicantListResponse(SimulationBase):
    items: list[ApplicantListItem]
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=100)
    total: int = Field(ge=0)


class FraudCheckResponse(SimulationBase):
    classification: str
    fraud_trigger_code: str | None = None
    fraud_risk: FraudRisk
    signals: list[str] = Field(default_factory=list)
    next_action: str
    rule_version: str | None = None
    model_name: str | None = None


class RecoveryCaseResponse(SimulationBase):
    id: UUID
    case_ref: str
    applicant_id: UUID
    reason_code: ReasonCode
    state: RecoveryState
    priority: str = Field(pattern=r"^P[0-3]$")
    recovery_score: int | None = Field(default=None, ge=0, le=100)
    fraud_risk: FraudRisk | None = None
    next_action: str | None = None
```

### 4.4 Pesan, Resubmission, Validasi, dan Eskalasi

```python
class AgentMessageCreate(SimulationBase):
    sender_type: str = Field(pattern=r"^(agent|staff)$")
    message_type: str = "text"
    content: str = Field(min_length=1, max_length=4000)
    action_key: str | None = None
    template_key: str | None = None
    idempotency_key: str = Field(min_length=1, max_length=120)


class ResubmissionCreate(SimulationBase):
    document_type: str = Field(pattern=r"^(ktp|selfie|npwp|bank_info|combined)$")
    file_ref: str = Field(min_length=1, max_length=255)
    source: str = "whatsapp_simulator"
    idempotency_key: str = Field(min_length=1, max_length=120)


class ValidationRequest(SimulationBase):
    validation_result: str = Field(pattern=r"^(passed|failed|needs_review)$")
    validation_summary: dict = Field(default_factory=dict)
    validated_by: str = "simulation_engine"
    idempotency_key: str = Field(min_length=1, max_length=120)


class EscalateRequest(SimulationBase):
    reason: str = Field(min_length=1, max_length=80)
    priority: str = Field(pattern=r"^P[0-3]$")
    note: str | None = Field(default=None, max_length=2000)
    requested_by: str = Field(pattern=r"^(agent|applicant|staff)$")
    idempotency_key: str = Field(min_length=1, max_length=120)


class StaffDecisionRequest(SimulationBase):
    staff_user_id: UUID
    decision: str = Field(
        pattern=r"^(request_more_information|allow_guided_recovery|resolve_no_recovery)$"
    )
    note: str = Field(min_length=1, max_length=2000)
    idempotency_key: str = Field(min_length=1, max_length=120)
```

### 4.5 Dashboard dan Laporan

```python
class FunnelStage(BaseModel):
    name: str
    count: int = Field(ge=0)
    denominator: int | None = Field(default=None, ge=0)
    rate: float | None = Field(default=None, ge=0, le=1)


class FunnelMetricsResponse(SimulationBase):
    cohort: str
    stages: list[FunnelStage]
    definitions: dict[str, str]


class ImpactMetric(BaseModel):
    numerator: int | None = Field(default=None, ge=0)
    denominator: int | None = Field(default=None, ge=0)
    value: float | int | None = None
    value_idr: int | None = Field(default=None, ge=0)
    label: str


class ImpactReportResponse(SimulationBase):
    cohort: str
    period: dict[str, str]
    metrics: dict[str, ImpactMetric]
    warning: str
```

### 4.6 Aturan Validasi Service Layer

- `is_simulation` wajib `TRUE` pada environment prototype.
- `applicant_id` pada resubmission harus memiliki case yang sesuai atau dibuat melalui orchestrator.
- Event dan pesan dengan `idempotency_key` yang sudah ada mengembalikan hasil sebelumnya.
- Pendaftar tidak dapat membaca `fraud_risk`, `signals`, atau catatan internal staf.
- Hanya staf CS/KYC atau admin yang dapat mengambil keputusan staf.
- `allow_guided_recovery` hanya boleh dipakai setelah staff review untuk case `human_review`.
- `resolve_no_recovery` harus membuat audit log dan event `recovery_resolved`.
- `opt_out` menutup follow-up otomatis dan mengubah consent/message state sesuai aturan simulasi.
- Validasi ulang tidak boleh menulis `kyc_approved` tanpa hasil `passed` dari service validasi.
- Nilai `Recovery Score`, `Fraud Risk`, dan priority adalah simulasi dan harus diberi label pada API/UI.

## 5. Data Dummy

### 5.1 Target Seed Funnel

Seed ini sengaja mengikuti angka brief:

| Tahap | Jumlah pendaftar |
|---|---:|
| Install | 100 |
| Homepage | 42 |
| Mulai KYC | 9 |
| Selesai KYC | 7 |
| Lolos approval | 5 |
| Transaksi pertama | 3 |

Catatan: angka ini adalah data brief yang dipakai sebagai seed simulasi, bukan hasil produksi.

### 5.2 Seed Users dan 100 Applicants

Statement berikut mengasumsikan PostgreSQL dan seluruh tabel pada bagian 1 sudah dibuat. `md5(... )::uuid` hanya dipakai untuk menghasilkan UUID deterministik pada seed demo.

```sql
-- Aktor internal demo.
INSERT INTO users (id, name, email, role, status) VALUES
('33333333-3333-3333-3333-333333333333', 'Sari CS KYC', 'sari.cs@example.test', 'cs_kyc_staff', 'active'),
('44444444-4444-4444-4444-444444444444', 'Dewi Marketing', 'dewi.marketing@example.test', 'admin_marketing', 'active');

-- 100 user dummy pendaftar.
INSERT INTO users (id, name, email, role, status)
SELECT
    md5('user-' || n)::uuid,
    'Applicant ' || LPAD(n::text, 3, '0'),
    'applicant-' || LPAD(n::text, 3, '0') || '@example.test',
    'investment_user',
    'active'
FROM generate_series(1, 100) AS s(n);

-- 100 applicants: status mengikuti event terakhir pada seed.
INSERT INTO applicants (
    id, user_id, external_ref, first_name, phone_masked,
    cohort_label, status, device_ref, is_simulation
)
SELECT
    md5('applicant-' || n)::uuid,
    md5('user-' || n)::uuid,
    'APP-' || LPAD(n::text, 3, '0'),
    CASE
        WHEN n = 6 THEN 'Raka'
        WHEN n = 7 THEN 'Maya'
        WHEN n = 8 THEN 'Dito'
        ELSE 'Applicant ' || LPAD(n::text, 3, '0')
    END,
    '+62-8XX-XXX-' || LPAD(n::text, 3, '0'),
    'simulation',
    CASE
        WHEN n <= 3 THEN 'first_transaction_completed'
        WHEN n <= 5 THEN 'first_transaction_pending'
        WHEN n IN (6, 7) THEN 'kyc_rejected'
        WHEN n = 8 THEN 'kyc_stuck'
        WHEN n = 9 THEN 'kyc_started'
        WHEN n <= 42 THEN 'homepage_viewed'
        ELSE 'installed'
    END,
    CASE WHEN n = 8 THEN 'SIM-SHARED-DEVICE-01' ELSE 'SIM-DEVICE-' || LPAD(n::text, 3, '0') END,
    TRUE
FROM generate_series(1, 100) AS s(n);
```

### 5.3 Seed Funnel Events 100 → 42 → 9 → 7 → 5 → 3

```sql
-- Semua 100 pendaftar memiliki event install.
INSERT INTO funnel_events (
    id, applicant_id, event_name, event_at, source,
    metadata, cohort_label, idempotency_key, is_simulation
)
SELECT
    md5('event-install-' || n)::uuid,
    md5('applicant-' || n)::uuid,
    'install',
    '2026-01-01T08:00:00+07:00'::timestamptz + (n * INTERVAL '1 minute'),
    'seed',
    '{}'::jsonb,
    'simulation',
    'seed-install-' || n,
    TRUE
FROM generate_series(1, 100) AS s(n);

-- 42 mencapai homepage.
INSERT INTO funnel_events (
    id, applicant_id, event_name, event_at, source,
    metadata, cohort_label, idempotency_key, is_simulation
)
SELECT
    md5('event-homepage-' || n)::uuid,
    md5('applicant-' || n)::uuid,
    'homepage_viewed',
    '2026-01-01T09:00:00+07:00'::timestamptz + (n * INTERVAL '2 minute'),
    'seed', '{}', 'simulation', 'seed-homepage-' || n, TRUE
FROM generate_series(1, 42) AS s(n);

-- 9 mulai KYC.
INSERT INTO funnel_events (
    id, applicant_id, event_name, event_at, source,
    metadata, cohort_label, idempotency_key, is_simulation
)
SELECT
    md5('event-kyc-started-' || n)::uuid,
    md5('applicant-' || n)::uuid,
    'kyc_started',
    '2026-01-02T09:00:00+07:00'::timestamptz + (n * INTERVAL '3 minute'),
    'seed', '{}', 'simulation', 'seed-kyc-started-' || n, TRUE
FROM generate_series(1, 9) AS s(n);

-- 7 menyelesaikan KYC. Applicant 6 dan 7 kemudian ditolak.
INSERT INTO funnel_events (
    id, applicant_id, event_name, event_at, source,
    metadata, cohort_label, idempotency_key, is_simulation
)
SELECT
    md5('event-kyc-completed-' || n)::uuid,
    md5('applicant-' || n)::uuid,
    'kyc_completed',
    '2026-01-02T10:00:00+07:00'::timestamptz + (n * INTERVAL '4 minute'),
    'seed', '{}', 'simulation', 'seed-kyc-completed-' || n, TRUE
FROM generate_series(1, 7) AS s(n);

-- 5 lolos approval.
INSERT INTO funnel_events (
    id, applicant_id, event_name, event_at, source,
    metadata, cohort_label, idempotency_key, is_simulation
)
SELECT
    md5('event-kyc-approved-' || n)::uuid,
    md5('applicant-' || n)::uuid,
    'kyc_approved',
    '2026-01-02T11:00:00+07:00'::timestamptz + (n * INTERVAL '5 minute'),
    'seed', '{}', 'simulation', 'seed-kyc-approved-' || n, TRUE
FROM generate_series(1, 5) AS s(n);

-- 3 melakukan transaksi pertama. Event ini hanya event simulasi.
INSERT INTO funnel_events (
    id, applicant_id, event_name, event_at, source,
    metadata, cohort_label, idempotency_key, is_simulation
)
SELECT
    md5('event-first-tx-' || n)::uuid,
    md5('applicant-' || n)::uuid,
    'first_transaction_completed',
    '2026-01-03T11:00:00+07:00'::timestamptz + (n * INTERVAL '5 minute'),
    'seed', '{}', 'simulation', 'seed-first-tx-' || n, TRUE
FROM generate_series(1, 3) AS s(n);

-- Dua applicant selesai KYC tetapi ditolak karena alasan yang dapat diperbaiki.
INSERT INTO funnel_events (
    id, applicant_id, event_name, event_at, source,
    metadata, cohort_label, idempotency_key, is_simulation
) VALUES
(
    md5('event-rejected-6')::uuid, md5('applicant-6')::uuid,
    'kyc_rejected', '2026-01-02T12:00:00+07:00', 'seed',
    '{"reason_code":"KTP_BLURRY"}', 'simulation', 'seed-rejected-6', TRUE
),
(
    md5('event-rejected-7')::uuid, md5('applicant-7')::uuid,
    'kyc_rejected', '2026-01-02T12:05:00+07:00', 'seed',
    '{"reason_code":"NPWP_MISMATCH"}', 'simulation', 'seed-rejected-7', TRUE
);

-- APP-006 pulih pada hasil demo: recovery rate dihitung dari event ini.
INSERT INTO funnel_events (
    id, applicant_id, event_name, event_at, source,
    metadata, cohort_label, idempotency_key, is_simulation
) VALUES
(
    md5('event-recovery-started-6')::uuid, md5('applicant-6')::uuid,
    'recovery_started', '2026-01-02T12:01:00+07:00', 'seed',
    '{"reason_code":"KTP_BLURRY"}', 'simulation', 'seed-recovery-started-6', TRUE
),
(
    md5('event-kyc-resubmitted-6')::uuid, md5('applicant-6')::uuid,
    'kyc_resubmitted', '2026-01-02T12:30:00+07:00', 'seed',
    '{"attempt_no":2}', 'simulation', 'seed-kyc-resubmitted-6', TRUE
),
(
    md5('event-kyc-approved-recovery-6')::uuid, md5('applicant-6')::uuid,
    'kyc_approved', '2026-01-02T12:35:00+07:00', 'seed',
    '{"source":"recovery_validation"}', 'simulation', 'seed-kyc-approved-recovery-6', TRUE
);

-- Satu kasus indikasi FraudShield: mulai KYC lalu masuk review.
INSERT INTO funnel_events (
    id, applicant_id, event_name, event_at, source,
    metadata, cohort_label, idempotency_key, is_simulation
) VALUES
(
    md5('event-rejected-8')::uuid, md5('applicant-8')::uuid,
    'kyc_rejected', '2026-01-02T12:10:00+07:00', 'seed',
    '{"fraud_trigger_code":"IDENTITY_FIELDS_INCONSISTENT"}', 'simulation', 'seed-rejected-8', TRUE
),
(
    md5('event-review-8')::uuid, md5('applicant-8')::uuid,
    'human_review_started', '2026-01-02T12:11:00+07:00', 'seed',
    '{"priority":"P1"}', 'simulation', 'seed-review-8', TRUE
);
```

### 5.4 Seed KYC Submissions dan Recovery Cases

```sql
INSERT INTO kyc_submissions (
    id, applicant_id, attempt_no, status, reason_code,
    document_type, file_ref, validation_summary,
    submitted_at, validated_at, is_simulation
) VALUES
(
    md5('kyc-submission-6')::uuid, md5('applicant-6')::uuid, 1,
    'rejected', 'KTP_BLURRY', 'ktp', 'dummy/APP-006/ktp-blurry.jpg',
    '{"document_quality":"blurry"}',
    '2026-01-02T11:50:00+07:00', '2026-01-02T12:00:00+07:00', TRUE
),
(
    md5('kyc-submission-7')::uuid, md5('applicant-7')::uuid, 1,
    'rejected', 'NPWP_MISMATCH', 'npwp', 'dummy/APP-007/npwp-ref.jpg',
    '{"identity_consistency":"mismatch"}',
    '2026-01-02T11:55:00+07:00', '2026-01-02T12:05:00+07:00', TRUE
),
(
    md5('kyc-submission-8')::uuid, md5('applicant-8')::uuid, 1,
    'needs_review', 'KYC_STUCK', 'combined', 'dummy/APP-008/combined-ref',
    '{"identity_fields":"conflict","resubmission_failures":2}',
    '2026-01-02T12:00:00+07:00', '2026-01-02T12:10:00+07:00', TRUE
);

INSERT INTO recovery_cases (
    id, case_ref, applicant_id, kyc_submission_id, reason_code, state,
    priority, next_action, recovery_score, fraud_risk,
    retry_count, is_simulation
) VALUES
(
    md5('recovery-case-6')::uuid, 'CASE-006', md5('applicant-6')::uuid,
    md5('kyc-submission-6')::uuid, 'KTP_BLURRY', 'guided_resubmission',
    'P2', 'resubmit_document', 84, 'low', 0, TRUE
),
(
    md5('recovery-case-7')::uuid, 'CASE-007', md5('applicant-7')::uuid,
    md5('kyc-submission-7')::uuid, 'NPWP_MISMATCH', 'human_review',
    'P1', 'needs_human_review', 55, 'medium', 0, TRUE
),
(
    md5('recovery-case-8')::uuid, 'CASE-008', md5('applicant-8')::uuid,
    md5('kyc-submission-8')::uuid, 'KYC_STUCK', 'human_review',
    'P1', 'needs_human_review', 20, 'high', 0, TRUE
),
(
    md5('recovery-case-5')::uuid, 'CASE-005', md5('applicant-5')::uuid,
    NULL, 'APPROVED_NO_FUNDING', 'funding_guidance',
    'P3', 'funding_guidance', NULL, 'low', 0, TRUE
);
```

### 5.5 Seed Consents, Fraud Checks, dan Pesan

```sql
INSERT INTO consents (
    id, applicant_id, consent_type, status, source, metadata, is_simulation
) VALUES
(
    md5('consent-6')::uuid, md5('applicant-6')::uuid,
    'recovery_message', 'opt_in', 'seed', '{}', TRUE
),
(
    md5('consent-7')::uuid, md5('applicant-7')::uuid,
    'recovery_message', 'opt_in', 'seed', '{}', TRUE
),
(
    md5('consent-8')::uuid, md5('applicant-8')::uuid,
    'recovery_message', 'opt_in', 'seed', '{}', TRUE
),
(
    md5('consent-5')::uuid, md5('applicant-5')::uuid,
    'recovery_message', 'opt_in', 'seed', '{}', TRUE
);

INSERT INTO fraud_checks (
    id, applicant_id, recovery_case_id, kyc_submission_id,
    classification, fraud_trigger_code, fraud_risk, next_action, signals, rule_version,
    model_name, model_version, feature_version, is_simulation
) VALUES
(
    md5('fraud-check-6')::uuid, md5('applicant-6')::uuid,
    md5('recovery-case-6')::uuid, md5('kyc-submission-6')::uuid,
    'correctable_data_issue', NULL, 'low', 'automatic_recovery', '[]', 'demo-rules-1',
    'isolation_forest_simulation', 'demo-1', 'features-1', TRUE
),
(
    md5('fraud-check-7')::uuid, md5('applicant-7')::uuid,
    md5('recovery-case-7')::uuid, md5('kyc-submission-7')::uuid,
    'needs_more_information', 'DOCUMENT_FIELDS_CHANGE_REPEATEDLY', 'medium', 'needs_human_review',
    '["DOCUMENT_FIELDS_CHANGE_REPEATEDLY"]', 'demo-rules-1',
    'isolation_forest_simulation', 'demo-1', 'features-1', TRUE
),
(
    md5('fraud-check-8')::uuid, md5('applicant-8')::uuid,
    md5('recovery-case-8')::uuid, md5('kyc-submission-8')::uuid,
    'possible_identity_fraud_indicator', 'IDENTITY_FIELDS_INCONSISTENT', 'high', 'needs_human_review',
    '["IDENTITY_FIELDS_INCONSISTENT","MANY_APPLICANTS_ONE_DEVICE","REPEATED_RESUBMISSION_FAILURE"]',
    'demo-rules-1', 'isolation_forest_simulation', 'demo-1', 'features-1', TRUE
);

INSERT INTO whatsapp_conversations (
    id, applicant_id, recovery_case_id, channel, status, is_simulation
) VALUES
(
    md5('conversation-6')::uuid, md5('applicant-6')::uuid,
    md5('recovery-case-6')::uuid, 'whatsapp_simulator', 'open', TRUE
),
(
    md5('conversation-8')::uuid, md5('applicant-8')::uuid,
    md5('recovery-case-8')::uuid, 'whatsapp_simulator', 'paused', TRUE
),
(
    md5('conversation-5')::uuid, md5('applicant-5')::uuid,
    md5('recovery-case-5')::uuid, 'whatsapp_simulator', 'open', TRUE
);

INSERT INTO whatsapp_messages (
    id, conversation_id, applicant_id, direction, sender_type,
    message_type, content, action_key, template_key,
    delivery_status, idempotency_key, is_simulation
) VALUES
(
    md5('message-6-1')::uuid, md5('conversation-6')::uuid,
    md5('applicant-6')::uuid, 'outbound', 'agent', 'text',
    'Foto KTP kamu belum cukup jelas. Silakan unggah ulang melalui halaman resmi SIMinvest.',
    'resubmit_document', 'KTP_BLURRY_GUIDANCE', 'simulated', 'seed-message-6-1', TRUE
),
(
    md5('message-8-1')::uuid, md5('conversation-8')::uuid,
    md5('applicant-8')::uuid, 'outbound', 'agent', 'text',
    'Kami perlu meninjau kembali data KYC kamu sebelum proses dapat dilanjutkan.',
    'request_human', 'NEUTRAL_HUMAN_REVIEW', 'simulated', 'seed-message-8-1', TRUE
),
(
    md5('message-5-1')::uuid, md5('conversation-5')::uuid,
    md5('applicant-5')::uuid, 'outbound', 'agent', 'text',
    'KYC kamu sudah disetujui pada simulasi ini. Kami dapat memandu langkah pendanaan pertama melalui alur resmi SIMinvest.',
    'funding_guidance', 'APPROVED_NO_FUNDING_GUIDANCE', 'simulated', 'seed-message-5-1', TRUE
);
```

### 5.6 Validasi Seed

Query ini memverifikasi jumlah funnel dari event, bukan dari status applicant.

```sql
SELECT
    event_name,
    COUNT(DISTINCT applicant_id) AS applicant_count
FROM funnel_events
WHERE cohort_label = 'simulation'
GROUP BY event_name
ORDER BY CASE event_name
    WHEN 'install' THEN 1
    WHEN 'homepage_viewed' THEN 2
    WHEN 'kyc_started' THEN 3
    WHEN 'kyc_completed' THEN 4
    WHEN 'kyc_approved' THEN 5
    WHEN 'first_transaction_completed' THEN 6
    ELSE 99
END;
```

Hasil yang diharapkan untuk enam event utama: `100`, `42`, `9`, `7`, `5`, dan `3`. Hasil tersebut adalah seed simulasi dari brief.

## 6. Ringkasan Perubahan dari Versi Lama

| Tabel/endpoint lama | Status | Alasan |
|---|---|---|
| `users` | Tetap, diperluas role | Tetap dibutuhkan untuk aktor dummy, staf CS/KYC, dan admin/marketing. |
| `devices` | Dihapus sebagai tabel utama | Referensi device simulasi cukup disimpan pada `applicants.device_ref`; sinyal shared device disimpan di `fraud_checks`. |
| `transactions` | Dihapus dari core recovery | Transaksi pertama direpresentasikan sebagai `funnel_events`; integrasi transaksi finansial nyata di luar scope. |
| `risk_analyses` | Diubah menjadi `fraud_checks` | Detection kini berfokus pada FraudShield untuk case KYC; `Recovery Score` disimpan di `recovery_cases`. |
| `alerts` | Dihapus | Diganti `whatsapp_messages`, `recovery_cases`, dan `audit_logs`; notifikasi recovery dikirim sebagai pesan simulator. |
| `verifications` | Dihapus | Diganti validasi `kyc_submissions` dan endpoint validasi ulang. |
| `cases` | Diubah menjadi `recovery_cases` | Case bukan lagi pemeriksaan transaksi, tetapi state machine pemulihan KYC. |
| `audit_logs` | Tetap | Jejak state, pesan, eskalasi, dan keputusan staf masih diperlukan. |
| `/api/v1/transactions` | Dihapus | Alur baru dimulai dari applicant dan funnel event. |
| `/api/v1/alerts` | Dihapus | Pesan recovery dikelola melalui conversations/messages. |
| `/api/v1/transactions/{id}/verification` | Diubah | Menjadi `/api/v1/kyc/submissions/{submission_id}/validate`. |
| `/api/v1/cases` | Diubah | Menjadi `/api/v1/recovery-cases` dan endpoint escalation/decision. |
| `/api/v1/reports` | Diubah | Menjadi `/api/v1/reports/impact` dan `/api/v1/dashboard/funnel`. |
| `/api/v1/transactions/stream` | Diubah | Menjadi `/api/v1/events/stream` untuk recovery case, pesan, dan dashboard. |
| PostgreSQL | Tetap | Masih menjadi persistence utama untuk prototype. |
| FastAPI | Tetap | Masih menjadi API dan boundary service layer. |
| React + Tailwind CSS | Tetap | Masih menjadi UI dashboard dan WhatsApp Simulator. |

## 7. Asumsi

- Semua data pada database dan API adalah data dummy untuk prototype SIMinvest.
- `users` tetap dipakai sebagai tabel aktor, sedangkan `applicants` menjadi entitas pendaftar utama.
- Role internal adalah `investment_user`, `cs_kyc_staff`, dan `admin_marketing`; autentikasi produksi tidak dibangun.
- Tabel `applicants`, `kyc_submissions`, `funnel_events`, `recovery_cases`, `whatsapp_messages`, `consents`, dan `fraud_checks` adalah persistence baru yang diperlukan oleh PRD dan arsitektur.
- `audit_logs` dipertahankan sebagai jejak audit prototype; ia belum immutable secara kriptografis.
- Semua nilai `is_simulation` harus `TRUE` pada environment hackathon.
- `file_ref` hanya merujuk ke file dummy; KTP, selfie, NPWP, dan data bank nyata tidak boleh disimpan.
- Funnel dihitung berdasarkan distinct applicant pada `funnel_events`, bukan berdasarkan angka status terakhir saja.
- Seed menghasilkan 100 install, 42 homepage, 9 mulai KYC, 7 selesai KYC, 5 approval, dan 3 transaksi pertama sesuai brief.
- Recovery cases untuk KTP buram, NPWP tidak cocok, dan satu indikasi FraudShield dibuat sebagai contoh seed; bukan distribusi kasus nyata.
- `Recovery Score`, `fraud_risk`, priority, threshold, dan rate pada laporan adalah simulasi/asumsi.
- `fraud_risk` dan signals internal tidak dikirim ke pendaftar melalui API atau pesan agen.
- WhatsApp yang tersedia adalah Simulator dengan webhook tiruan; integrasi WhatsApp Business API nyata membutuhkan adapter, verifikasi keamanan, consent, dan peninjauan kebijakan lanjutan.
- Endpoint webhook dan semua action penting harus idempotent.
- Pydantic menangani validasi bentuk; service layer menangani ownership, role, consent, opt-out, dan transisi state.
- SSE bersifat opsional dan dapat diganti polling/refresh; status final selalu dibaca dari PostgreSQL.
- API tidak menjalankan transaksi finansial nyata, approval KYC nyata, OCR produksi, biometrik, atau keputusan fraud produksi.
- Laporan dampak hanya bersifat deskriptif dari data simulasi dan tidak boleh dipresentasikan sebagai penghematan CAC atau peningkatan conversion aktual.

## 8. Ringkasan Perubahan

| Keputusan kanonik | Implementasi pada `API_DATABASE.md` |
|---|---|
| Sumber kebenaran API/database | Nama tabel, kolom, endpoint, dan state pada dokumen ini menjadi kontrak utama dokumen lain. |
| `case_ref` | Ditambahkan pada `recovery_cases`, unik, format `CASE-001`, tersedia pada response list/detail dan seed `CASE-005` sampai `CASE-008`. |
| `fraud_trigger_code` | Ditambahkan pada `fraud_checks`; trigger seperti `IDENTITY_FIELDS_INCONSISTENT` tidak digunakan sebagai `reason_code`. |
| Enum `ReasonCode` bersih | Enum hanya memuat `KTP_BLURRY`, `SELFIE_BLURRY`, `NPWP_MISMATCH`, `BANK_INFO_MISMATCH`, `KYC_STUCK`, `APPROVED_NO_FUNDING`, dan `FUNDED_NO_FIRST_TRANSACTION`. |
| Seed APP-005 | Ditambahkan recovery case `CASE-005`, consent `opt_in`, `whatsapp_conversations`, dan pesan awal `APPROVED_NO_FUNDING_GUIDANCE`. |
| Seed recovery APP-006 | Ditambahkan event `recovery_started`, `kyc_resubmitted`, dan `kyc_approved`; recovery rate harus dihitung dari event, bukan hard-coded. |
| Filter `GET /api/v1/applicants` | Mendukung `priority`, `fraud_risk`, dan `recovery_state`; response memuat `case_id`, `case_ref`, `recovery_state`, `priority`, `fraud_risk`, dan `consent_status`. |
| `case_id` pada daftar applicant | Ditambahkan pada `ApplicantListItem` dan contoh response agar UI dapat memanggil detail recovery case dengan ID kanonik. |
| `next_action` FraudShield | Ditambahkan pada `fraud_checks`, `FraudCheckResponse`, seed, dan contoh response; routing staf memakai `needs_human_review`. |
| Status applicant | `human_review` dihapus dari `ApplicantStatus`; state tersebut hanya berada pada `recovery_cases.state`. |
| Constraint reason/fraud | SQL membatasi `kyc_submissions.reason_code` dan `recovery_cases.reason_code` ke `ReasonCode`, serta `fraud_trigger_code` ke daftar trigger FraudShield. |
| Detail recovery case | `GET /api/v1/recovery-cases/{case_id}` menyertakan objek `conversation` dan daftar `messages`, selain data KYC, FraudShield, dan audit. |
| Consent | `consents` menyimpan status terakhir dengan `UNIQUE (applicant_id, consent_type)`; histori perubahan opt-in/opt-out dicatat melalui `audit_logs`. |
| Status kanonik | `kyc_approved` adalah funnel event/status applicant; `funding_guidance` adalah recovery state; `needs_human_review` adalah classification/next action; `human_review` adalah `recovery_cases.state`. |

