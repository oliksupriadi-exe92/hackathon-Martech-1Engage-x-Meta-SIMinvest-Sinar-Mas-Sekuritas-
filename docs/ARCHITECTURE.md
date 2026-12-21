# Architecture Document

## SIM Recovery Agent dengan Modul FraudShield

**Perusahaan:** SIMinvest, aplikasi investasi ritel digital milik Sinar Mas Sekuritas  
**Status:** Prototype hackathon  
**Stack wajib:** Python + FastAPI, machine learning sederhana, rule-based detection, AI Agent, React + Tailwind CSS, PostgreSQL  
**Kanal demo:** WhatsApp Simulator berbasis web  
**Data:** Seluruh data pendaftar, percakapan, skor, threshold, dan hasil dampak pada prototype adalah data dummy atau simulasi/asumsi.

Dokumen ini menjelaskan arsitektur teknis untuk alur pemulihan KYC sampai transaksi pertama. Ia menggantikan arsitektur lama yang berfokus pada deteksi transaksi mencurigakan. Istilah dan batas produk harus dibaca bersama [PRD.md](PRD.md).

### Glossary Status Kanonik

| Istilah | Makna kanonik |
|---|---|
| `kyc_approved` | Funnel event/status pada `applicants`, bukan state recovery. |
| `funding_guidance` | State recovery setelah applicant menerima event/status `kyc_approved`. |
| `needs_more_information` | Classification internal ketika data belum cukup. |
| `needs_human_review` | Nilai kanonik `next_action` dari classifier atau FraudShield untuk routing ke staf. |
| `human_review` | Hanya nilai `recovery_cases.state` setelah case diarahkan ke Recovery Queue/staf. |
| `fraud_trigger_code` | Kode sinyal FraudShield; bukan `reason_code`. |
| Eskalasi | `recovery_cases.state='human_review'` + `recovery_actions` + `audit_logs`; UI-nya bernama Recovery Queue. |

## 1. Gambaran Arsitektur

### 1.1 Prinsip Arsitektur

Arsitektur menggunakan pola web sederhana dengan FastAPI sebagai backend, React + Tailwind CSS sebagai frontend, PostgreSQL sebagai penyimpanan, dan komponen intelligence yang dipisahkan dari route API. Setiap keputusan penting disimpan sebagai event atau audit log agar status recovery dapat ditelusuri.

```text
Browser
  ├─ Dashboard
  ├─ WhatsApp Simulator
  └─ Recovery Queue
          │ REST / SSE opsional
          ▼
FastAPI Application
  ├─ Funnel Event Tracker
  ├─ Recovery Orchestrator
  ├─ KYC Reason Classifier
  ├─ FraudShield
  ├─ AI Agent
  ├─ Message/Webhook API
  └─ Reporting API
          │
          ▼
PostgreSQL
```

### 1.2 Komponen dan Fungsi

| Komponen | Fungsi utama | Batasan prototype |
|---|---|---|
| **Funnel Event Tracker** | Menerima dan menyimpan event seperti `install`, `homepage_viewed`, `kyc_started`, `kyc_rejected`, `kyc_resubmitted`, `kyc_approved`, `funding_started`, dan `first_transaction_completed`. | Event berasal dari seed data, simulator, atau endpoint internal; bukan tracking produksi penuh. |
| **Classifier alasan gagal KYC** | Mengubah hasil KYC simulasi menjadi `reason_code`, label, confidence/availability, sumber sinyal, dan tindakan berikutnya. | Klasifikasi berbasis aturan atau input terkontrol; bukan OCR, biometrik, atau model KYC produksi. |
| **Modul FraudShield** | Memeriksa konsistensi data, pengulangan pengiriman, konteks perangkat bila tersedia, dan sinyal lain untuk membedakan `correctable_data_issue` dari `possible_identity_fraud_indicator`. | Risk score dan threshold adalah simulasi/asumsi. Modul tidak memberi vonis fraud. |
| **Recovery Orchestrator / Scheduler** | Menentukan state recovery, memilih template/prompt, mencegah pesan berulang, menjadwalkan follow-up simulasi, dan menghentikan alur saat opt-out atau eskalasi. | Scheduler dapat berjalan in-process atau sebagai job sederhana; tidak menjamin delivery atau SLA produksi. |
| **AI Agent** | Menyusun pesan personal, menjelaskan alasan, memberi panduan resubmission, membantu alur pendanaan, dan menyarankan eskalasi berdasarkan konteks terstruktur. | AI tidak boleh mengubah status KYC/FraudShield atau membuat keputusan final. Fallback template wajib tersedia. |
| **WhatsApp Simulator** | Menyediakan chat UI untuk demo dan endpoint webhook tiruan untuk pesan masuk/keluar. | Tidak mengirim pesan WhatsApp nyata dan tidak menggunakan kredensial Meta. |
| **Recovery Queue** | Menampilkan kasus recovery yang perlu ditinjau staf CS/KYC, ringkasan percakapan, alasan, sinyal FraudShield, prioritas simulasi, dan audit trail. Kasus staf memakai `recovery_cases.state='human_review'`. | Role dan akses masih dummy, bukan IAM produksi. |
| **Dashboard** | Menampilkan funnel, antrean recovery, status FraudShield, recovery rate, first-transaction rate, dan ringkasan dampak simulasi. | Dashboard tidak boleh dipresentasikan sebagai hasil produksi atau proyeksi aktual. |

### 1.3 Tanggung Jawab Backend FastAPI

FastAPI menjadi boundary untuk frontend, simulator, dan layanan internal. Tanggung jawabnya:

- memvalidasi request dan role;
- menerima funnel event dan webhook tiruan;
- menjalankan orkestrasi recovery secara deterministik untuk demo;
- menyimpan applicant, `kyc_submissions`, classification, `fraud_checks`, `whatsapp_messages`, `recovery_actions`, dan audit event;
- memanggil AI Agent dengan context yang sudah diminimalkan;
- menyediakan endpoint antrean dan dashboard; dan
- mempublikasikan perubahan status ke frontend melalui SSE atau refresh/polling fallback.

Contoh endpoint konseptual:

| Method | Endpoint | Pengguna | Tujuan |
|---|---|---|---|
| `POST` | `/api/v1/simulator/webhook` | WhatsApp Simulator | Menerima pesan atau aksi pengguna tiruan. |
| `GET` | `/api/v1/applicants` | Staf, admin | Daftar pendaftar dengan filter status/reason/priority/fraud risk/recovery state. |
| `GET` | `/api/v1/recovery-cases/{case_id}` | Pendaftar terkait, staf, admin | Detail case, `whatsapp_conversations`, `whatsapp_messages`, dan data internal sesuai role. |
| `POST` | `/api/v1/recovery-cases/{case_id}/messages` | Agent/staf | Mengirim pesan agen atau staf. |
| `POST` | `/api/v1/applicants/{applicant_id}/kyc/resubmissions` | Pendaftar/simulator | Submit unggahan ulang dummy. |
| `POST` | `/api/v1/kyc/submissions/{submission_id}/validate` | Service/staf | Menjalankan validasi ulang simulasi. |
| `POST` | `/api/v1/recovery-cases/{case_id}/escalate` | Agent/pendaftar/staf | Mengubah state menjadi `human_review` dan mencatat action/audit. |
| `POST` | `/api/v1/recovery-cases/{case_id}/decision` | Staf CS/KYC, admin | Menyimpan keputusan staf. |
| `GET` | `/api/v1/dashboard/funnel` | Staf/admin | Mengambil metrik funnel simulasi. |
| `GET` | `/api/v1/reports/impact` | Admin/marketing, staf | Mengambil laporan dampak deskriptif. |
| `GET` | `/api/v1/events/stream` | Frontend sesuai role | Menerima pembaruan status opsional melalui SSE. |

Endpoint tersebut adalah kontrak arsitektural tingkat tinggi. Detail skema request/response perlu diselaraskan dengan implementasi dan dokumen API saat tahap coding.

### 1.4 Model Status Recovery

Status berikut digunakan untuk memisahkan state bisnis dari status pesan. Nilai threshold dan timeout yang memengaruhi transisi adalah simulasi/asumsi. `kyc_approved` adalah event/status applicant, bukan state recovery.

```text
detected
  → agent_contacted
  → guided_resubmission
  → awaiting_resubmission
  → revalidation_pending
  → funding_guidance
  → first_transaction_pending
  → resolved

detected / agent_contacted / revalidation_pending
  → human_review
  → resolved

state apa pun sebelum selesai → opted_out
```

### 1.5 Penyimpanan PostgreSQL

Tabel konseptual yang dibutuhkan untuk alur baru:

| Tabel | Isi |
|---|---|
| `users` | Aktor prototype dan role dummy untuk pendaftar, staf CS/KYC, dan admin/marketing. |
| `applicants` | Identitas dummy minimum, role/cohort, status recovery, dan label simulasi. |
| `funnel_events` | Event funnel, waktu, sumber event, cohort, dan metadata simulasi. |
| `kyc_submissions` | Attempt KYC, reason code recovery, file reference dummy, dan hasil validasi. |
| `fraud_checks` | Classification, `fraud_trigger_code`, `fraud_risk`, signals, model/rule version, dan disclaimer. |
| `recovery_cases` | `case_ref`, state recovery, next action, prioritas simulasi, score, retry, dan owner. |
| `whatsapp_conversations` | Satu percakapan per applicant/case dengan status dan metadata. |
| `whatsapp_messages` | Pesan masuk/keluar, sender, channel simulator, template, timestamp, dan delivery simulasi. |
| `consents` | Status terakhir opt-in/opt-out per applicant dan jenis consent; histori perubahan dicatat pada `audit_logs`. |
| `recovery_actions` | Aksi agent/staf dan transisi state recovery. |
| `audit_logs` | Perubahan state, actor, action, before/after, dan referensi objek. |

Indeks minimal perlu disiapkan untuk `applicants.status`, `recovery_cases.state`, `recovery_cases.next_action`, `funnel_events.event_name`, dan timestamp. Penyimpanan KTP/selfie nyata tidak diperlukan dan dilarang untuk data prototype.

## 2. Diagram Alur

Diagram berikut menunjukkan alur utama yang diminta PRD: pendaftar macet/ditolak dipilah, diperiksa FraudShield, lalu dipulihkan otomatis atau dieskalasi. Semua node yang menyatakan validasi atau approval adalah proses simulasi pada hackathon.

```mermaid
flowchart TD
    A[Pendaftar macet atau ditolak] --> B[Funnel Event Tracker mencatat event]
    B --> C[Classifier alasan gagal KYC]
    C --> D[FraudShield memeriksa sinyal dan konsistensi]
    D --> E{Klasifikasi simulasi}

    E -->|Correctable data issue| F[Recovery Orchestrator memilih langkah]
    F --> G[AI Agent menyusun pesan personal]
    G --> H[WhatsApp Simulator mengirim pesan]
    H --> I[Pendaftar memilih dan mengunggah ulang data simulasi]
    I --> J[Webhook tiruan menerima aksi]
    J --> K[Validasi ulang KYC simulasi]
    K --> L{Hasil validasi ulang}
    L -->|Lulus| M[Status KYC approved]
    L -->|Masih bermasalah| F

    E -->|Possible identity fraud indicator| N[Recovery Queue / human_review]
    E -->|Tidak cukup informasi| O[AI Agent meminta klarifikasi]
    O --> H
    N --> P[Staf CS/KYC meninjau kasus]
    P -->|Minta data tambahan| H
    P -->|Selesaikan secara manual| M
    P -->|Tolak/akhiri sesuai proses simulasi| Q[Kasus resolved dengan catatan]

    M --> R[Recovery Orchestrator memulai panduan pendanaan]
    R --> S[AI Agent memandu transaksi pertama]
    S --> T[Event first_transaction_completed]
    T --> U[Dashboard memperbarui funnel dan laporan simulasi]
    Q --> U
```

### 2.1 Alur Fallback

- Jika AI Agent gagal, `Recovery Orchestrator` mengambil template rule-based dari `reason_code`.
- Jika webhook simulator gagal, UI menampilkan error dan pengguna dapat mengulangi aksi; state database tidak boleh dianggap berhasil.
- Jika FraudShield tidak dapat menghasilkan assessment, gunakan `classification=needs_more_information` dan `next_action=needs_human_review`; jika diarahkan ke staf, set `recovery_cases.state=human_review`.
- Jika SSE tidak tersedia, frontend melakukan refresh/polling sederhana terhadap endpoint REST.

## 3. Diagram Sequence untuk Kasus KTP Buram

Contoh berikut menggambarkan satu kasus `KTP_BLURRY`. Nama, waktu, dan status adalah data simulasi.

```mermaid
sequenceDiagram
    autonumber
    actor Applicant as Pendaftar
    participant UI as WhatsApp Simulator
    participant API as FastAPI API
    participant Tracker as Funnel Event Tracker
    participant Classifier as KYC Reason Classifier
    participant Fraud as FraudShield
    participant Orchestrator as Recovery Orchestrator
    participant Validator as Validation Service
    participant Agent as AI Agent
    participant DB as PostgreSQL

    API->>Tracker: record(kyc_rejected, APP-001)
    Tracker->>DB: INSERT funnel_event
    API->>Classifier: classify(kyc_submission=KTP_BLURRY)
    Classifier-->>API: reason_code=KTP_BLURRY
    API->>Fraud: assess(applicant, kyc_submission, context)
    Fraud->>DB: INSERT fraud_checks
    Fraud-->>API: correctable_data_issue + fraud_risk=low + signals
    API->>Orchestrator: start_recovery(case, reason_code)
    Orchestrator->>DB: INSERT recovery_case(state=detected)
    Orchestrator->>Agent: compose_guidance(context_minimized)
    Agent-->>Orchestrator: message + actions(resubmit, human, opt_out)
    Orchestrator->>DB: INSERT whatsapp_messages
    Orchestrator->>UI: webhook response / message event
    UI-->>Applicant: Tampilkan pesan dan langkah foto ulang

    Applicant->>UI: Pilih "Unggah ulang"
    UI->>API: POST /api/v1/simulator/webhook
    API->>DB: INSERT whatsapp_messages + recovery_actions
    API->>Orchestrator: transition(awaiting_resubmission)
    Applicant->>UI: Kirim file dummy yang lebih jelas
    UI->>API: POST /api/v1/applicants/{applicant_id}/kyc/resubmissions
    API->>Tracker: record(kyc_resubmitted, APP-001)
    API->>Orchestrator: transition(revalidation_pending)
    API->>Validator: validate(kyc_submission)
    Validator-->>API: validation=passed (simulasi)
    API->>DB: INSERT kyc_submissions + UPDATE recovery_cases
    API->>Tracker: record(kyc_approved, APP-001)
    API->>Orchestrator: transition(funding_guidance)
    API->>Agent: compose_funding_guidance(context)
    Agent-->>API: panduan pendanaan dan transaksi pertama
    API->>DB: INSERT whatsapp_messages
    API-->>UI: success + next_action=first_transaction_pending
    UI-->>Applicant: Tampilkan panduan transaksi pertama
```

### 3.1 Invarian Sequence

- Pesan recovery hanya dibuat setelah ada klasifikasi dan pemeriksaan FraudShield.
- `kyc_approved` hanya dapat dicatat setelah event validasi ulang simulasi berhasil.
- Agent tidak dapat mengubah `kyc_submissions`, `fraud_checks`, atau state tanpa service API.
- Setiap perubahan state memiliki audit log atau event yang dapat ditelusuri.
- Bila pengguna memilih opt-out, orchestrator menghentikan follow-up otomatis.

## 4. Diagram Komponen

```mermaid
flowchart LR
    subgraph Client[Browser Client]
        ApplicantUI[WhatsApp Simulator Chat UI]
        StaffUI[Recovery Queue UI]
        DashboardUI[Dashboard Funnel UI]
        EventClient[SSE / Refresh Client]
    end

    subgraph FastAPI[FastAPI Application]
        Router[API Router dan Role Guard]
        Webhook[Simulator Webhook Handler]
        Funnel[Funnel Event Tracker]
        Classifier[KYC Reason Classifier]
        Fraud[FraudShield Module]
        Recovery[Recovery Orchestrator]
        Scheduler[Message Scheduler / Retry Guard]
        Agent[AI Agent Adapter]
        Queue[Recovery Queue Service]
        Reports[Dashboard and Reporting Service]
        Stream[Event Stream / SSE]
    end

    subgraph Persistence[PostgreSQL]
        Users[(users)]
        Applicants[(applicants)]
        Events[(funnel_events)]
        KYC[(kyc_submissions)]
        FraudChecks[(fraud_checks)]
        Cases[(recovery_cases)]
        Conversations[(whatsapp_conversations)]
        Messages[(whatsapp_messages)]
        Consents[(consents)]
        Actions[(recovery_actions)]
        Audit[(audit_logs)]
    end

    ApplicantUI -->|REST + simulated webhook| Router
    StaffUI -->|REST| Router
    DashboardUI -->|REST| Router
    EventClient -->|SSE atau refresh| Stream

    Router --> Webhook
    Router --> Funnel
    Router --> Queue
    Router --> Reports
    Router --> Users
    Webhook --> Recovery
    Funnel --> Events
    Classifier --> KYC
    Recovery --> Classifier
    Recovery --> Fraud
    Recovery --> Agent
    Recovery --> Scheduler
    Queue --> Cases
    Reports --> Events
    Reports --> Cases
    Reports --> FraudChecks
    Reports --> Applicants

    Funnel --> Applicants
    Funnel --> Events
    Classifier --> KYC
    Fraud --> FraudChecks
    Recovery --> Cases
    Recovery --> Conversations
    Recovery --> Messages
    Recovery --> Consents
    Scheduler --> Messages
    Queue --> Actions
    Queue --> Users
    Recovery --> Audit
    Queue --> Audit
    Agent -->|structured context| Recovery
    Recovery --> Stream
    Stream --> EventClient
```

### 4.1 Batas Tanggung Jawab Komponen

- **Router** hanya menangani transport, validasi bentuk request, dan role guard; business rule berada di service.
- **Funnel Event Tracker** tidak menghitung metrik dari pesan; ia menyimpan event yang menjadi sumber perhitungan.
- **Classifier** menghasilkan alasan KYC dan tidak memutuskan fraud.
- **FraudShield** menghasilkan assessment dan sinyal; keputusan eskalasi diterapkan oleh `Recovery Orchestrator`.
- **Recovery Orchestrator** adalah pemilik state machine recovery dan idempotency action.
- **AI Agent** hanya menghasilkan teks/action terstruktur dari context yang diberikan.
- **Scheduler** mengatur follow-up simulasi dan batas retry; ia tidak menjamin pengiriman kanal nyata.
- **Recovery Queue** menjadi boundary staf untuk kasus `human_review` yang tidak boleh diproses otomatis. Eskalasi dicatat melalui `recovery_cases`, `recovery_actions`, dan `audit_logs`; tidak ada tabel khusus eskalasi.
- **Dashboard Service** hanya membaca event dan state yang tersimpan; dashboard tidak boleh mengubah state melalui query.

## 5. Integrasi WhatsApp

### 5.1 Simulasi untuk Prototype

Karena akses WhatsApp Business API nyata tidak tersedia selama hackathon, WhatsApp digantikan oleh dua bagian:

> AI Agent pada prototype ini adalah simulasi konsep Meta Business Agent; integrasi WhatsApp Business API nyata berada di luar cakupan.

1. **Chat UI:** layar React yang menyerupai percakapan, menampilkan pesan agen, pilihan aksi, upload file dummy, opt-out, dan permintaan bantuan manusia.
2. **Endpoint webhook tiruan:** endpoint FastAPI yang menerima event dari UI seolah-olah berasal dari kanal pesan, misalnya `message_received`, `button_clicked`, `document_uploaded`, atau `opt_out`.

Contoh payload webhook tiruan:

```json
{
  "channel": "whatsapp_simulator",
  "event_type": "document_uploaded",
  "conversation_id": "CONV-001",
  "applicant_id": "APP-001",
  "payload": {
    "document_type": "ktp",
    "file_ref": "dummy/ktp-clear.jpg"
  },
  "is_simulation": true
}
```

Webhook tiruan harus melewati service yang sama dengan aksi kanal lain: validasi, pencatatan message/event, transisi orchestrator, dan audit log. UI tidak boleh langsung mengubah status di database.

### 5.2 Rencana Integrasi Nyata — Asumsi Lanjutan

Bagian ini adalah **asumsi/rencana lanjutan**, bukan kemampuan prototype saat ini. Jika akses resmi tersedia dan tim compliance menyetujui, adapter kanal dapat diubah menjadi:

```text
WhatsApp Business API / provider resmi
        ↓ webhook HTTPS terverifikasi
WhatsAppChannelAdapter
        ↓ canonical MessageEvent
Recovery Orchestrator
        ↓ outbound message command
WhatsAppChannelAdapter
        ↓ API provider resmi
```

Hal yang perlu diverifikasi sebelum integrasi nyata:

- mekanisme opt-in, opt-out, dan template message;
- autentikasi serta verifikasi signature webhook;
- aturan kategori dan frekuensi pesan;
- retry, idempotency key, status delivery, dan penanganan duplicate event;
- perlindungan data KTP/selfie dan batas data yang boleh masuk ke AI Agent;
- penyimpanan secret, audit akses, retensi, dan penghapusan data; serta
- persetujuan pemilik proses, legal/compliance, security, dan kebijakan WhatsApp Business.

### 5.3 Abstraksi Adapter Kanal

Backend sebaiknya menggunakan interface sederhana agar simulator tidak mengunci desain ke vendor:

```python
class MessageChannel(Protocol):
    def send_text(self, conversation_id: str, text: str, actions: list[str]) -> str: ...
    def send_template(self, conversation_id: str, template_key: str, data: dict) -> str: ...
    def normalize_inbound(self, payload: dict) -> "MessageEvent": ...
```

Implementasi prototype:

- `SimulatorChannel`: menulis pesan ke PostgreSQL dan mengirim event ke browser.

Implementasi masa depan yang masih berupa asumsi:

- `WhatsAppBusinessChannel`: memanggil API resmi dan memverifikasi webhook.

## 6. Struktur Folder Project

Struktur berikut mengikuti komponen pada dokumen ini. Nama file bersifat kontrak arsitektural yang disarankan; perubahan nama harus tetap menjaga batas tanggung jawab dan disepakati sebelum implementasi.

### 6.1 Backend — FastAPI

```text
backend/
├── app/
│   ├── main.py                              # Entry point FastAPI
│   ├── api/
│   │   ├── deps.py                          # DB session dan role context
│   │   ├── routes_funnel.py                 # Funnel event tracker API
│   │   ├── routes_applicants.py             # Daftar/detail pendaftar
│   │   ├── routes_recovery_cases.py         # Recovery case dan state/action
│   │   ├── routes_simulator.py              # Webhook tiruan WhatsApp
│   │   ├── routes_dashboard.py              # Funnel dan laporan
│   │   └── routes_stream.py                 # SSE opsional
│   ├── core/
│   │   ├── config.py                        # Environment dan feature flags
│   │   └── security.py                      # Role dummy dan access guard
│   ├── db/
│   │   ├── session.py                       # Koneksi PostgreSQL
│   │   ├── models.py                        # Model persistence
│   │   └── migrations/                      # Migration schema
│   ├── schemas/
│   │   ├── applicant.py                     # Pendaftar dan status KYC
│   │   ├── funnel.py                        # Funnel event
│   │   ├── kyc.py                           # KYC submission dan reason
│   │   ├── fraudshield.py                   # Fraud check dan signal
│   │   ├── recovery.py                      # Case, state, next action
│   │   ├── whatsapp_message.py              # whatsapp_messages dan webhook payload
│   │   ├── recovery_queue.py                # Queue human_review dan staff action
│   │   └── dashboard.py                     # DTO metrik simulasi
│   ├── services/
│   │   ├── funnel_event_service.py          # Simpan dan query event
│   │   ├── applicant_service.py             # Query pendaftar
│   │   ├── recovery_orchestrator.py         # State machine recovery
│   │   ├── kyc_classifier.py                # Klasifikasi alasan KYC
│   │   ├── validation_service.py            # Validasi ulang simulasi
│   │   ├── recovery_queue_service.py        # Antrean human_review dan aksi staf
│   │   ├── dashboard_service.py             # Agregasi funnel/report
│   │   └── audit_service.py                 # Audit state/action
│   ├── fraudshield/
│   │   ├── engine.py                        # Entry point FraudShield
│   │   ├── rules.py                         # Rule konsistensi data
│   │   ├── scoring.py                       # Risk score simulasi
│   │   └── fallback.py                      # Fallback bila engine gagal
│   ├── ai_agent/
│   │   ├── agent.py                         # AI Agent adapter
│   │   ├── prompts.py                       # Prompt dan batas respons
│   │   ├── context.py                       # Context minimization
│   │   └── fallback.py                      # Template berbasis reason code
│   ├── channels/
│   │   ├── base.py                          # Interface channel
│   │   ├── simulator.py                     # WhatsApp Simulator adapter
│   │   └── webhook.py                       # Normalisasi webhook tiruan
│   ├── scheduler/
│   │   ├── recovery_scheduler.py            # Follow-up simulasi
│   │   └── retry_guard.py                   # Batas retry dan deduplikasi
│   ├── realtime/
│   │   ├── event_bus.py                     # Publisher in-process
│   │   └── sse_manager.py                   # Stream perubahan UI
│   └── seed/
│       ├── scenarios.py                     # Skenario KYC recovery
│       └── seed_data.py                     # Data dummy dan event funnel
├── tests/
│   ├── test_funnel_events.py
│   ├── test_kyc_classifier.py
│   ├── test_fraudshield.py
│   ├── test_recovery_orchestrator.py
│   ├── test_simulator_webhook.py
│   └── test_recovery_queue.py
├── requirements.txt
└── README.md
```

### 6.2 Frontend — React + Tailwind CSS

```text
frontend/
├── src/
│   ├── main.jsx                            # Entry point React
│   ├── App.jsx                             # Routing dan app shell
│   ├── api/
│   │   ├── client.js                       # HTTP client dan error mapping
│   │   ├── applicants.js                   # Applicant/recovery API
│   │   ├── simulator.js                    # Webhook dan aksi chat tiruan
│   │   ├── recovery_cases.js               # Queue dan staff action API
│   │   └── dashboard.js                    # Funnel/report API
│   ├── realtime/
│   │   └── useRecoveryEvents.js            # SSE atau fallback refresh
│   ├── components/
│   │   ├── SimulationBanner.jsx            # Label Data simulasi
│   │   ├── FunnelChart.jsx                 # Grafik tahap funnel
│   │   ├── FunnelStageCard.jsx             # Ringkasan satu tahap funnel
│   │   ├── CaseTable.jsx                   # Daftar recovery case
│   │   ├── CaseRow.jsx                     # Baris case dengan case_ref
│   │   ├── RecoveryQueueTable.jsx          # Antrean kasus human_review
│   │   ├── RecoveryStatusBadge.jsx         # Status recovery
│   │   ├── RiskBadge.jsx                   # Fraud Risk internal dengan prop internal
│   │   ├── FraudShieldPanel.jsx            # Classification dan signal
│   │   ├── ReasonTag.jsx                   # Alasan KYC dan langkah
│   │   ├── PriorityBadge.jsx               # Prioritas recovery
│   │   ├── RecoveryScoreCard.jsx           # Recovery Score simulasi
│   │   ├── ChatBubble.jsx                  # Bubble pesan
│   │   ├── ChatActionButtons.jsx           # Resubmit/human/opt-out
│   │   ├── UploadSimulation.jsx            # Upload file dummy
│   │   ├── Timeline.jsx                    # Jejak event/pesan/audit
│   │   ├── ImpactCard.jsx                  # Metrik dampak
│   │   ├── BeforeAfterFunnel.jsx           # Perbandingan cohort
│   │   ├── StaffDecisionModal.jsx          # Keputusan staf
│   │   └── EmptyErrorState.jsx             # State UI standar
│   ├── layouts/
│   │   └── AppLayout.jsx                   # Navigasi role dummy
│   ├── pages/
│   │   ├── Dashboard.jsx                   # Funnel dan laporan
│   │   ├── RecoveryChat.jsx                # WhatsApp Simulator
│   │   ├── ApplicantDetail.jsx             # Detail recovery
│   │   ├── RecoveryQueue.jsx                # Queue staf CS/KYC
│   │   └── RecoveryReports.jsx             # Riwayat dan dampak simulasi
│   ├── hooks/
│   │   ├── useRecoveryCase.js
│   │   ├── useRecoveryCases.js
│   │   └── useRole.js
│   ├── state/
│   │   └── appStore.js                     # State UI ringan
│   ├── styles/
│   │   └── index.css
│   └── utils/
│       ├── formatDate.js
│       ├── statusLabels.js
│       └── simulationLabels.js
├── public/
├── package.json
├── tailwind.config.js
└── README.md
```

## 7. Keputusan Teknis & Trade-off

| Keputusan | Alasan | Trade-off / risiko | Mitigasi prototype |
|---|---|---|---|
| FastAPI sebagai API | Cocok dengan Python, validasi Pydantic, dan komponen ML/rule-based. | Belum mencakup kebutuhan keamanan dan skalabilitas produksi. | Pisahkan router, service, engine, dan channel adapter. |
| React + Tailwind CSS | Cepat membuat chat simulator, queue, dan dashboard responsif. | Design system belum lengkap. | Buat komponen reusable dan state loading/error/empty. |
| PostgreSQL | Cocok untuk relasi applicant, event, case, message, dan audit. | Perlu migration dan seed lokal. | Sediakan schema minimal dan reset seed untuk demo. |
| Funnel event sebagai sumber metrik | Menjaga dashboard dapat ditelusuri sampai event asalnya. | Event dummy tidak mewakili data produksi. | Beri `cohort_label=simulation` dan tampilkan definisi metrik. |
| Rule-based KYC classifier | Mudah dijelaskan dan stabil untuk skenario demo. | Tidak memahami variasi data nyata. | Sediakan `needs_human_review` ketika sinyal tidak cukup. |
| FraudShield terpisah dari classifier | Kesalahan data dan indikasi risiko memiliki tujuan keputusan berbeda. | Memerlukan kontrak data antar modul. | Gunakan output terstruktur: classification, fraud_trigger_code, fraud_risk, signals, dan next_action. |
| AI Agent dengan context terbatas | Pesan lebih natural tetapi tetap dibatasi data dan action. | Respons dapat tidak konsisten atau layanan tidak tersedia. | Fallback template; Agent dilarang mengubah status atau keputusan. |
| Recovery Orchestrator sebagai state machine | Transisi recovery mudah diuji dan diaudit. | State dapat menjadi kompleks jika fitur bertambah. | Batasi state MVP dan gunakan event idempotent. |
| Scheduler in-process/job sederhana | Cukup untuk reminder simulasi tanpa dependensi tambahan. | Tidak tahan restart atau multi-instance. | Persist next action; message broker/worker produksi di luar scope. |
| WhatsApp Simulator dengan webhook tiruan | Demo tidak bergantung pada akses API eksternal. | Tidak membuktikan delivery, policy, atau UX WhatsApp nyata. | Gunakan channel adapter dan tandai semua event simulasi. |
| SSE atau polling fallback | Dashboard dan queue dapat segera memperlihatkan perubahan. | SSE in-process tidak cocok untuk multi-instance. | Status final selalu dibaca dari REST + PostgreSQL. |
| Role dummy | Memadai untuk menunjukkan batas akses pendaftar, staf, dan admin. | Bukan autentikasi produksi. | Pisahkan route berdasarkan role dan beri label prototype. |
| Synchronous orchestration untuk demo | Alur KYC recovery terlihat langsung. | Request dapat lambat jika AI/validasi eksternal nyata. | Gunakan adapter mock/deterministik; async worker menjadi rencana masa depan. |

### 7.1 Prioritas Implementasi Tim

1. **Backend:** applicant, funnel event, recovery case, simulator webhook, dan PostgreSQL seed.
2. **Classifier + FraudShield:** alasan KYC, sinyal, classification, dan fallback.
3. **Orchestrator + AI Agent:** state machine, pesan personal, opt-out, dan eskalasi.
4. **Frontend:** chat simulator, recovery queue, dashboard funnel, dan laporan.
5. **Integrasi demo:** skenario KTP buram, kasus berisiko, validasi ulang, approval, dan panduan transaksi pertama.

## 8. Ringkasan Perubahan dari Versi Lama

| Bagian versi lama | Status | Alasan perubahan |
|---|---|---|
| Judul dan use case FraudShield AI transaksi mencurigakan | Diubah | Produk baru adalah SIM Recovery Agent; FraudShield menjadi modul pemeriksaan di alur recovery KYC. |
| Dashboard Monitoring transaksi | Diubah | Dashboard sekarang berfokus pada funnel KYC, recovery queue, approval, dan transaksi pertama. |
| `Transaction Service` sebagai pusat alur | Diubah | `Recovery Orchestrator` menjadi pusat state machine; transaksi pertama hanya salah satu event akhir. |
| Rule deteksi nominal/perangkat transaksi | Diubah | Diganti/ditambah classifier alasan KYC dan sinyal konsistensi identitas simulasi. |
| Anomaly detection transaksi | Diubah | FraudShield dipakai untuk membedakan masalah data yang dapat diperbaiki dan indikasi pemalsuan; bukan penilaian transaksi utama. |
| Fraud Alert dan verifikasi transaksi | Dihapus dari alur utama | Diganti pesan recovery, resubmission, validasi ulang KYC, dan recovery queue. |
| AI Assistant untuk menjelaskan risk score | Diubah | Menjadi AI Agent yang menyusun pesan personal, panduan perbaikan, dan panduan transaksi pertama. |
| Verifikasi pengguna “mengenali/tidak mengenali transaksi” | Dihapus | Tidak sesuai dengan problem KYC recovery baru. Opt-out dan request human tetap dipertahankan sebagai aksi chat. |
| Antrean petugas keamanan | Diubah | Menjadi Recovery Queue untuk staf CS/KYC dengan konteks recovery dan FraudShield. |
| SSE untuk perubahan transaksi | Diubah | Dipakai opsional untuk perubahan recovery case, message, recovery queue, dan dashboard. |
| Endpoint `/api/v1/transactions/*` | Diubah | Diganti endpoint resmi applicant, recovery case, simulator webhook, recovery action, dan dashboard. |
| Tabel `transactions`, `risk_analyses`, `alerts`, `verifications` | Diubah | Fokus persistence dipindah ke `applicants`, `funnel_events`, `kyc_submissions`, `recovery_cases`, `whatsapp_messages`, dan `recovery_actions`. |
| Notifikasi SMS/WhatsApp/email produksi di luar scope | Dipertahankan dan diperjelas | WhatsApp nyata tetap di luar scope; simulator chat dan webhook tiruan menjadi bagian MVP. |
| Role pengguna investasi, petugas keamanan, admin | Diubah | Label baru: pendaftar, staf CS/KYC, dan admin/marketing. |
| Audit trail | Tetap | Recovery, FraudShield, pesan, eskalasi, dan perubahan status tetap harus dapat ditelusuri. |
| PostgreSQL | Tetap | Tetap menjadi penyimpanan utama. |
| FastAPI | Tetap | Tetap menjadi API backend dan boundary integrasi. |
| React + Tailwind CSS | Tetap | Tetap menjadi UI untuk dashboard dan simulator chat. |

## 9. Asumsi

- SIMinvest adalah platform nyata, tetapi seluruh data yang diproses prototype adalah data dummy.
- WhatsApp Business API nyata belum tersedia selama hackathon; `WhatsApp Simulator` adalah kanal demo resmi untuk MVP.
- Rencana adapter ke WhatsApp Business API nyata adalah asumsi lanjutan yang membutuhkan verifikasi legal/compliance, security, dan kebijakan WhatsApp Business.
- KTP, selfie, NPWP, informasi bank, nomor telepon, dan data nasabah nyata tidak boleh dimasukkan ke database atau prompt AI prototype.
- `Funnel Event Tracker` menerima event simulasi yang cukup untuk menghitung tahap install, homepage, KYC, approval, dan transaksi pertama.
- Classifier alasan KYC menggunakan hasil KYC simulasi atau rule sederhana; OCR, biometrik, face matching, dan liveness production tidak dibangun.
- FraudShield menggunakan rule-based detection dan/atau model sederhana/mock yang output-nya konsisten untuk demo.
- Recovery Score, `fraud_risk`, threshold, confidence, prioritas, retry limit, batas frekuensi pesan, dan timeout adalah simulasi/asumsi; semuanya bukan standar produksi.
- FraudShield tidak menyatakan pengguna pasti melakukan fraud. Sinyal yang tidak jelas diarahkan ke peninjauan manusia atau permintaan informasi tambahan.
- AI Agent hanya menghasilkan pesan dan action yang diizinkan; keputusan status tetap berada pada `Recovery Orchestrator` dan service yang tervalidasi.
- Scheduler dapat berjalan dalam satu proses backend atau job sederhana; worker durable dan message broker berada di luar scope.
- SSE dapat diganti polling/refresh jika koneksi stream tidak stabil pada demo.
- Autentikasi dan otorisasi memakai role dummy selama perbedaan akses tetap terlihat dan diuji.
- Semua pesan recovery tunduk pada opt-in/opt-out simulasi. Mekanisme nyata harus diverifikasi sebelum integrasi eksternal.
- Dashboard hanya menyajikan metrik deskriptif dari event simulasi dan tidak mengklaim penurunan CAC atau peningkatan conversion aktual.
- Struktur folder dan endpoint pada dokumen ini adalah rancangan baru; detail implementasi harus tetap konsisten dengan PRD dan kontrak API yang disepakati tim.
- Target utama adalah alur demo end-to-end: KTP buram → klasifikasi → FraudShield → pesan → unggah ulang → validasi ulang → approval → panduan transaksi pertama, dengan eskalasi sebagai jalur aman.

## 10. Ringkasan Perubahan

| Area | Perubahan kanonik | Hasil pada `ARCHITECTURE.md` |
|---|---|---|
| Nama tabel KYC | `kyc_results` → `kyc_submissions` | Seluruh diagram, sequence, tanggung jawab, dan struktur folder memakai `kyc_submissions`. |
| Nama tabel FraudShield | `fraudshield_assessments` → `fraud_checks` | Sequence dan diagram komponen menyimpan hasil pada `fraud_checks`, dengan `classification`, `fraud_trigger_code`, `fraud_risk`, dan `signals`. |
| Percakapan dan pesan | `conversations`/`messages` → `whatsapp_conversations`/`whatsapp_messages` | Persistence dan sequence memakai nama tabel kanonik; detail percakapan diakses dari recovery case. |
| Eskalasi | Tidak ada tabel `escalations` | Eskalasi direpresentasikan oleh `recovery_cases.state='human_review'`, `recovery_actions`, dan `audit_logs`. |
| Queue dan modul | Modul escalation diganti `recovery_cases`/`recovery_queue` | Folder backend, service, test, komponen, dan halaman frontend menggunakan nama `recovery_queue` atau `recovery_cases`. |
| State | `kyc_approved` bukan recovery state | `kyc_approved` diperlakukan sebagai funnel event/status applicant; state recovery memakai `funding_guidance` setelah approval dan `human_review` untuk tinjauan staf. |
| Endpoint | Mengikuti endpoint resmi API | Tidak ada endpoint `/conversations/...` atau `/escalations/...`; endpoint resmi recovery case dan action digunakan. |
| Meta Business Agent | Pemetaan prototype | AI Agent pada prototype ini adalah simulasi konsep Meta Business Agent; integrasi WhatsApp Business API nyata berada di luar cakupan. |

