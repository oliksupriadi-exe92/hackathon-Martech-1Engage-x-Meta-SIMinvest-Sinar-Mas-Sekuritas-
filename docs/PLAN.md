# Implementation Plan

## SIM Recovery Agent dengan Modul FraudShield

**Hackathon:** Martech Hackathon (1Engage x Meta)  
**Perusahaan:** SIMinvest, aplikasi investasi ritel digital milik Sinar Mas Sekuritas  
**Status:** Prototype hackathon  
**Stack:** Python + FastAPI, rule-based detection, machine learning sederhana, AI Agent, React + Tailwind CSS, PostgreSQL  
**Kanal demo:** WhatsApp Simulator berbasis web  
**Data:** Semua data, skor, threshold, dan hasil dampak adalah data dummy atau simulasi/asumsi.

### Glossary Status Kanonik

| Istilah | Makna kanonik |
|---|---|
| `kyc_approved` | Funnel event/status applicant, bukan state recovery. |
| `funding_guidance` | State recovery setelah applicant menerima event/status `kyc_approved`. |
| `needs_more_information` | Classification internal ketika data belum cukup. |
| `needs_human_review` | Nilai kanonik `next_action` untuk routing ke staf. |
| `human_review` | Hanya nilai `recovery_cases.state` setelah case masuk Recovery Queue. |
| `fraud_trigger_code` | Kode sinyal FraudShield; bukan `reason_code`. |
| Eskalasi | `recovery_cases.state='human_review'` + `recovery_actions` + `audit_logs`; halaman staf disebut Recovery Queue. |

> AI Agent pada prototype ini adalah simulasi konsep Meta Business Agent; integrasi WhatsApp Business API nyata berada di luar cakupan.

Rencana ini memprioritaskan alur yang dapat didemokan terlebih dahulu: klasifikasi alasan KYC → FraudShield stub → satu recovery end-to-end → simulator chat → dashboard funnel. Modul FraudShield lengkap dan fitur tambahan dikerjakan setelah MVP stabil.

## 1. Pembagian Tugas Tim 5 Orang

| Peran | Tanggung jawab | Deliverable |
|---|---|---|
| **1. Backend/API Engineer** | Mendesain FastAPI, service layer, PostgreSQL migration, endpoint applicant/KYC/recovery, webhook simulator, validasi state, dan audit log. | API `/api/v1/...` berjalan, tabel `applicants`, `kyc_submissions`, `funnel_events`, `recovery_cases`, `whatsapp_messages`, `consents`, `fraud_checks`, dan `audit_logs`; response error konsisten; seed dapat diulang. |
| **2. Rule Engine + ML + Modul Fraud** | Membuat classifier reason code, FraudShield stub berbasis seed/rule untuk MVP, lalu rule lengkap, Recovery Score, Fraud Risk, dan model sederhana setelah MVP. | Classifier seluruh reason code; stub APP-008 mengembalikan `classification`, `fraud_trigger_code`, `fraud_risk`, `signals`, dan `next_action`; rule tests; fallback aman; FraudShield lengkap setelah MVP. |
| **3. AI Agent + WhatsApp Simulator Engineer** | Membuat system prompt, action whitelist, template fallback, chat state, webhook tiruan, opt-out, dan batas pesan simulasi. | WhatsApp Simulator dapat mengirim/menerima pesan, tombol resubmit/human/opt-out, menyimpan `whatsapp_messages`, memanggil recovery API, dan tetap berjalan saat AI Agent tidak tersedia. |
| **4. Frontend Dashboard Engineer** | Membangun React + Tailwind CSS, routing, state loading/error/empty/success, Dashboard Funnel, Daftar Kasus, Detail Kasus, Recovery Queue, dan Laporan Dampak. | UI responsif dengan `SimulationBanner`, `FunnelChart`, `CaseTable`, `RiskBadge`, `ReasonTag`, `ChatBubble`, `ImpactCard`, integrasi endpoint, dan fallback refresh jika SSE tidak tersedia. |
| **5. PM / Presentasi / UI-UX** | Menjaga scope PRD, menyusun wireframe dan istilah UI, menyiapkan seed scenario, acceptance checklist, naskah, timer, serta koordinasi integrasi lintas peran. | Prioritas backlog, keputusan istilah, checklist Definition of Done, skenario maksimal 5 menit, naskah juri, review UX/privasi, dan koordinasi dry run. |

### 1.1 Kontrak Kolaborasi

| Pasangan kerja | Kesepakatan yang harus dibuat |
|---|---|
| Backend ↔ Rule/ML | Schema classifier, `fraud_checks`, `recovery_score`, `fraud_risk`, `signals`, dan `next_action`. |
| Backend ↔ AI/Simulator | Payload webhook, `idempotency_key`, action yang diizinkan, status conversation, dan event yang dibuat. |
| Backend ↔ Frontend | Endpoint, query filter, status, format error, role visibility, dan field `is_simulation`. |
| Rule/ML ↔ AI/Simulator | Label internal tidak pernah masuk pesan pengguna; template hanya memakai `reason_code` dan `allowed_actions`. |
| Frontend ↔ PM/UI-UX | Wireframe, warna status, label simulasi, urutan demo, dan acceptance criteria per halaman. |

### 1.2 Aturan Kerja Tim

- Semua perubahan status melalui service API; frontend tidak mengubah database langsung.
- Setiap event dan webhook memiliki `idempotency_key`.
- Setiap pull request/merge harus menyebutkan tahap plan dan acceptance criteria yang dipenuhi.
- Semua angka baru diberi label `simulasi/asumsi` sebelum ditampilkan di UI atau presentasi.
- Setelah checkpoint MVP gagal, tim memperbaiki alur utama sebelum menambah fitur tambahan.

## 2. Timeline Bertahap

Timeline menggunakan tahap relatif agar dapat disesuaikan dengan durasi hackathon. Setiap tahap memiliki checkpoint yang harus lolos sebelum tahap berikutnya dimulai.

### Tahap 0 — Penyelarasan dan Setup

**Tujuan:** Menyamakan scope, istilah, seed, dan kontrak antaranggota.

- [ ] Konfirmasi `PRD.md`, `ARCHITECTURE.md`, `DETECTION.md`, `API_DATABASE.md`, dan `UI_DEMO.md` sebagai acuan kerja.
- [ ] Bekukan MVP: classifier alasan, FraudShield stub, recovery KTP buram, alur CASE-005, WhatsApp Simulator, Dashboard Funnel, dan audit minimum.
- [ ] Konfirmasi role dummy: pendaftar, staf CS/KYC, admin/marketing.
- [ ] Konfirmasi state minimum: `detected`, `agent_contacted`, `guided_resubmission`, `awaiting_resubmission`, `revalidation_pending`, `funding_guidance`, `first_transaction_pending`, `human_review`, `resolved`, `opted_out`.
- [ ] Konfirmasi endpoint dan tabel sesuai `API_DATABASE.md`.
- [ ] Siapkan repository structure backend/frontend.
- [ ] Siapkan PostgreSQL lokal dan migration kosong.
- [ ] Tetapkan data seed 100 → 42 → 9 → 7 → 5 → 3.
- [ ] Tetapkan skenario `CASE-006` (APP-006) KTP buram, `CASE-005` (APP-005) approved belum funding, dan `CASE-008` (APP-008) indikasi fraud.
- [ ] Pastikan semua data memakai label `simulation` dan tidak ada data identitas nyata.

**Checkpoint:** Semua anggota dapat menjalankan shell aplikasi, database kosong, dan seed dummy dasar.

### Tahap 1 — MVP Fondasi Data dan API

**Tujuan:** Menyimpan applicant, event funnel, case, message, consent, dan audit dengan kontrak API yang stabil.

- [ ] Buat tabel `users` dan `applicants`.
- [ ] Buat tabel `kyc_submissions`, `funnel_events`, dan `recovery_cases`.
- [ ] Buat tabel `whatsapp_conversations`, `whatsapp_messages`, `consents`, `fraud_checks`, `recovery_actions`, dan `audit_logs`.
- [ ] Implementasikan seed 100 applicants dan event funnel brief.
- [ ] Implementasikan `GET /api/v1/applicants`.
- [ ] Implementasikan `GET /api/v1/recovery-cases/{case_id}`.
- [ ] Implementasikan `GET /api/v1/dashboard/funnel`.
- [ ] Implementasikan validasi role, ownership, `is_simulation`, dan idempotency.
- [ ] Implementasikan error JSON yang konsisten: `code`, `message`, `details`, `is_simulation`.

**Checkpoint:** API dapat menampilkan daftar applicant, detail case, dan metrik 100/42/9/7/5/3 dari PostgreSQL.

### Tahap 2 — MVP Klasifikasi Alasan dan Satu Recovery End-to-End

**Tujuan:** Menyelesaikan alur MVP utama: KTP buram → pesan → unggah ulang → validasi ulang → KYC approved → funding guidance, serta alur CASE-005 untuk pengguna approved yang belum mendanai.

- [ ] Implementasikan classifier minimal `KTP_BLURRY`.
- [ ] Tambahkan struktur reason code untuk `SELFIE_BLURRY`, `NPWP_MISMATCH`, `BANK_INFO_MISMATCH`, `KYC_STUCK`, `APPROVED_NO_FUNDING`, dan `FUNDED_NO_FIRST_TRANSACTION`.
- [ ] Implementasikan recovery case `CASE-006` (external ref `APP-006`) dengan `state=guided_resubmission`.
- [ ] Implementasikan `POST /api/v1/recovery-cases/{case_id}/messages`.
- [ ] Implementasikan `POST /api/v1/applicants/{applicant_id}/kyc/resubmissions`.
- [ ] Implementasikan `POST /api/v1/kyc/submissions/{submission_id}/validate`.
- [ ] Simpan event `recovery_started`, `kyc_resubmitted`, dan `kyc_approved`.
- [ ] Pindahkan case ke `funding_guidance` setelah validasi simulasi `passed`.
- [ ] Pastikan seed `CASE-005` memiliki reason `APPROVED_NO_FUNDING`, applicant status `first_transaction_pending`, recovery state `funding_guidance`, consent, conversation, dan pesan awal.
- [ ] Pastikan pesan tidak meminta OTP, PIN, password, atau data identitas lengkap.
- [ ] Sediakan FraudShield stub berbasis seed/rule sederhana yang mengembalikan `classification`, `fraud_trigger_code`, `fraud_risk`, `signals`, dan `next_action` untuk `CASE-008`/APP-008.

**Checkpoint MVP-1:** `CASE-006` dapat pulih dari awal sampai `kyc_approved`, dan `CASE-005` dapat menampilkan panduan pendanaan tanpa membuka database secara manual.

### Tahap 3 — MVP WhatsApp Simulator

**Tujuan:** Menyediakan pengalaman chat end-to-end yang stabil untuk demo.

- [ ] Buat halaman `WhatsApp Simulator` sesuai wireframe `UI_DEMO.md`.
- [ ] WhatsApp Simulator memuat `conversation` dan `messages` dari `GET /api/v1/recovery-cases/{case_id}`; tidak membuat endpoint percakapan terpisah.
- [ ] Implementasikan `POST /api/v1/simulator/webhook`.
- [ ] Tampilkan `ChatBubble`, `ChatActionButtons`, `UploadSimulation`, bantuan staf, dan opt-out.
- [ ] Hubungkan tombol **Unggah ulang**, **Bantuan staf**, dan **Berhenti menerima pesan** ke endpoint resmi.
- [ ] Simpan inbound/outbound event ke `whatsapp_messages`.
- [ ] Implementasikan fallback template jika AI Agent/provider tidak tersedia.
- [ ] Hentikan follow-up otomatis setelah `opt_out`, `human_review`, atau `resolved`.
- [ ] Uji duplicate webhook menggunakan `idempotency_key`.
- [ ] Pastikan `RecoveryQueueTable` dapat membuka detail menggunakan `case_id` dan menampilkan `case_ref`.

**Checkpoint MVP-2:** Presenter dapat menjalankan percakapan KTP buram, memuat `conversation` dan `messages` dari detail recovery case, mengunggah file dummy, serta melihat balasan sukses/fallback. `RecoveryQueueTable` dapat membuka case terkait.

### Tahap 4 — MVP Dashboard Funnel dan Case UI

**Tujuan:** Membuat hasil teknis dapat dilihat juri dan staf.

- [ ] Buat `Dashboard Funnel` dengan tahapan install, homepage, mulai KYC, selesai, disetujui, transaksi pertama.
- [ ] Buat `Daftar Kasus Recovery` dengan filter `priority`, `fraud_risk`, `recovery_state`, status, reason code, dan role visibility.
- [ ] Gunakan `CaseTable`, `CaseRow`, dan `RecoveryQueueTable` sesuai kontrak komponen UI.
- [ ] Buat `Detail Kasus Recovery` dengan reason, Recovery Score simulasi, timeline pesan, dan audit.
- [ ] Pastikan detail case memuat `case_id` untuk navigasi, `case_ref` untuk tampilan, serta `conversation` dan `messages` dari response recovery case.
- [ ] Buat `Laporan Dampak` dengan numerator/denominator dan label simulasi.
- [ ] Buat state loading, empty, error, success, dan no-after-cohort; nilai AFTER harus `Belum tersedia` sampai dihitung dari event.
- [ ] Tambahkan SSE opsional melalui `GET /api/v1/events/stream` atau fallback refresh.
- [ ] Pastikan Dashboard membaca event `funnel_events`, bukan angka hard-coded.

**Checkpoint MVP-3:** Dashboard, `CaseTable`, `RecoveryQueueTable`, detail case, simulator chat yang memuat `conversation`/`messages` dari detail recovery case, dan laporan dapat digunakan dalam satu alur demo.

### Tahap 5 — Modul FraudShield

**Prasyarat:** MVP-1 sampai MVP-3 lulus. Jangan mulai tahap ini jika recovery KTP buram atau alur CASE-005 belum stabil. FraudShield stub untuk routing APP-008 sudah termasuk MVP; tahap ini menyempurnakan rule dan modelnya.

**Tujuan:** Menambahkan pemeriksaan yang membedakan masalah data biasa dari indikasi yang perlu ditinjau staf.

- [ ] Implementasikan rule `IDENTITY_FIELDS_INCONSISTENT`.
- [ ] Implementasikan rule `MANY_APPLICANTS_ONE_DEVICE`.
- [ ] Implementasikan rule `REPEATED_RESUBMISSION_FAILURE`.
- [ ] Tambahkan `DOCUMENT_FIELDS_CHANGE_REPEATEDLY` dan `KYC_RESULT_CONFLICT` jika waktu cukup.
- [ ] Simpan assessment pada `fraud_checks` dengan `rule_version` dan `is_simulation`.
- [ ] Implementasikan `Fraud Risk` low/medium/high sebagai kategori internal simulasi.
- [ ] Implementasikan `Recovery Score` 0–100 sebagai routing simulasi.
- [ ] Terapkan matriks: low + score tinggi → automatic recovery; medium → Recovery Queue; high → hold dan `next_action=needs_human_review`.
- [ ] Buat `CASE-008` (external ref `APP-008`) dengan tiga sinyal dan alur `human_review`.
- [ ] Pastikan label Fraud Risk tidak muncul di WhatsApp Simulator pendaftar.
- [ ] Tambahkan test false positive untuk shared device yang memiliki alasan sah.

**Checkpoint FraudShield lengkap:** `CASE-006` tetap dapat recovery, `CASE-008` ditahan dan masuk Recovery Queue dengan `state=human_review`, tanpa tuduhan fraud kepada pengguna. FraudShield stub untuk routing dasar sudah diuji pada MVP; tahap ini menambah rule/model lengkap.

### Tahap 6 — Fitur Tambahan Setelah MVP

Fitur di bawah hanya dikerjakan setelah MVP dan modul FraudShield stabil. Tidak ada fitur di luar PRD.

- [ ] Tambahkan classifier behavior untuk semua reason code dengan template yang sesuai.
- [ ] Tambahkan Isolation Forest untuk sinyal anomali recovery atau mock adapter deterministik.
- [ ] Tambahkan Logistic Regression peluang pulih jika data dummy dan evaluasi cukup.
- [ ] Perdalam interaksi pendanaan untuk `APPROVED_NO_FUNDING` dan tambahkan alur `FUNDED_NO_FIRST_TRANSACTION` setelah MVP.
- [ ] Tambahkan pengambilan alih staf dan keputusan `request_more_information`, `allow_guided_recovery`, `resolve_no_recovery`.
- [ ] Tambahkan filter dan sorting lanjutan pada CaseTable/RecoveryQueueTable.
- [ ] Tambahkan metrik recovery rate dan first-transaction rate per cohort.
- [ ] Tambahkan unit/integration test tambahan untuk retry, opt-out, dan duplicate webhook.
- [ ] Tambahkan accessibility dan responsive polish yang tidak mengubah scope.
- [ ] Tambahkan ekspor laporan simulasi hanya jika waktu tersisa.

### Tahap 7 — Stabilitas dan Freeze Demo

- [ ] Jalankan clean setup dari laptop presentasi.
- [ ] Jalankan migration dan seed dari database kosong.
- [ ] Jalankan smoke test semua endpoint utama.
- [ ] Jalankan dry run skenario KTP buram, approved belum transaksi, FraudShield, dan laporan.
- [ ] Pastikan semua halaman memiliki `Data simulasi`.
- [ ] Pastikan tidak ada stack trace, data sensitif, atau label internal Fraud Risk di chat pengguna.
- [ ] Siapkan fallback AI Agent, fallback SSE, dan screenshot/video backup.
- [ ] Bekukan fitur baru setelah timer demo memenuhi 5 menit.

## 3. Definition of Done untuk MVP

MVP dinyatakan selesai apabila seluruh checklist prioritas berikut terpenuhi.

### Fungsional Backend dan Data

- [ ] PostgreSQL dapat dibuat dari migration bersih.
- [ ] Seed menghasilkan 100 install, 42 homepage, 9 mulai KYC, 7 selesai KYC, 5 approved, dan 3 transaksi pertama.
- [ ] `GET /api/v1/applicants` mengembalikan daftar pendaftar dan filter dasar.
- [ ] `GET /api/v1/recovery-cases/{case_id}` mengembalikan detail case sesuai role.
- [ ] `GET /api/v1/dashboard/funnel` menghitung metrik dari `funnel_events`.
- [ ] Classifier dapat mengembalikan `KTP_BLURRY` dan struktur reason code lain.
- [ ] `POST /api/v1/recovery-cases/{case_id}/messages` menyimpan pesan agen.
- [ ] `POST /api/v1/applicants/{applicant_id}/kyc/resubmissions` menyimpan attempt resubmission.
- [ ] `POST /api/v1/kyc/submissions/{submission_id}/validate` dapat menghasilkan `passed` pada seed demo.
- [ ] Event `kyc_resubmitted` dan `kyc_approved` tercatat setelah validasi simulasi berhasil.
- [ ] `POST /api/v1/simulator/webhook` idempotent dan tidak membuat event duplikat.
- [ ] Semua perubahan state penting tercatat pada `audit_logs` atau `recovery_actions`.

### Fungsional Frontend

- [ ] Dashboard Funnel menampilkan tahapan 100/42/9/7/5/3 dan definisi metrik.
- [ ] Daftar Kasus Recovery dapat dibuka dan difilter dengan `priority`, `fraud_risk`, dan `recovery_state`.
- [ ] Detail Kasus menampilkan alasan, Recovery Score berlabel simulasi, Fraud Risk internal melalui `RiskBadge internal=true`, `conversation`, `messages`, dan timeline.
- [ ] WhatsApp Simulator dapat menampilkan pesan agen dan action buttons.
- [ ] WhatsApp Simulator memakai `case_ref` pada header dan memuat percakapan dari detail recovery case.
- [ ] Upload file hanya menggunakan referensi file dummy.
- [ ] Pengguna dapat memilih bantuan staf dan opt-out.
- [ ] Setelah validasi lulus, UI menampilkan KYC approved dan panduan pendanaan.
- [ ] Catatan internal staf tidak muncul di chat pendaftar.
- [ ] Loading, empty, error, success, dan disabled state tersedia pada layar utama.

### Guardrail dan Konsistensi

- [ ] Semua layar memiliki `Data simulasi`.
- [ ] Tidak ada UI yang meminta OTP, PIN, password, atau data identitas lengkap melalui chat.
- [ ] AI Agent memiliki fallback template.
- [ ] FraudShield stub MVP untuk `CASE-008`/APP-008 mengembalikan `classification`, `fraud_trigger_code`, `fraud_risk`, `signals`, dan `next_action=needs_human_review`.
- [ ] Jika SSE gagal, refresh/polling tetap memperbarui status.
- [ ] Tidak ada klaim approval KYC produksi, penurunan CAC aktual, atau akurasi fraud.
- [ ] Alur utama selesai maksimal 5 menit pada dry run.

## 4. Risiko & Batasan

| Risiko/batasan | Dampak | Mitigasi saat hackathon | Rencana pengembangan lanjutan |
|---|---|---|---|
| WhatsApp Business API nyata tidak tersedia | Tidak dapat membuktikan delivery, template, dan policy kanal nyata. | Gunakan WhatsApp Simulator + webhook tiruan; semua event diberi label simulasi. | Buat adapter WhatsApp Business API resmi setelah akses, consent, security review, dan kebijakan diverifikasi. |
| Data dummy tidak mewakili nasabah nyata | Tidak dapat menyimpulkan conversion, fraud rate, atau dampak CAC. | Gunakan seed 100/42/9/7/5/3 dan tampilkan warning pada dashboard. | Kumpulkan dataset berlabel dengan governance, baseline, dan evaluasi yang sesuai. |
| False positive FraudShield | Kasus sah dapat ditahan atau dieskalasi. | Jangan memberi vonis; gunakan review staf, tampilkan sinyal internal, dan uji shared-device yang sah. | Kalibrasi rule/model, ukur precision/recall/FPR/FNR, dan lakukan review threshold. |
| False negative FraudShield | Kasus berisiko dapat masuk recovery otomatis. | Kombinasikan sinyal, batasi resubmission, gunakan human-in-the-loop, dan eskalasi saat data konflik. | Tambahkan data berlabel, adversarial testing, monitoring drift, dan governance keputusan. |
| Privasi data KTP/selfie | Data identitas dapat terekspos melalui UI, database, atau prompt AI. | Pakai file dummy, `file_ref`, data minimization, role guard, dan larangan mengirim file nyata. | Terapkan enkripsi, secret management, retention/deletion, access audit, dan security testing. |
| Kepatuhan consent dan WhatsApp | Pesan recovery produksi dapat melanggar proses consent atau policy kanal. | Consent hanya simulasi; sediakan opt-out; jangan mengklaim compliance. | Verifikasi opt-in/opt-out, template, frequency limit, jam kirim, legal/compliance, dan policy WhatsApp Business. |
| Keterbatasan waktu tim | Fitur tambahan mengganggu alur inti dan membuat demo tidak stabil. | Mengerjakan MVP dahulu, checkpoint wajib, freeze fitur setelah Tahap 4. | Pecah roadmap ke kualitas, integrasi, evaluasi model, dan produksi. |
| AI Agent tidak tersedia/tidak konsisten | Pesan bisa kosong atau tidak mengikuti guardrail. | Prompt terstruktur, action whitelist, fallback template berbasis reason code. | Provider abstraction, evaluasi output, logging, guardrail otomatis, dan human review. |
| Scheduler/SSE in-process | Follow-up atau event dapat hilang saat restart/multi-instance. | Persist state di PostgreSQL; gunakan satu instance dan refresh fallback. | Gunakan worker durable, message broker/shared pub-sub, retry, dan observability. |
| Role dummy | Tidak merepresentasikan keamanan produksi. | Pisahkan akses UI/API berdasarkan role dan batasi data internal. | Integrasikan identity provider, session management, MFA, dan authorization policy. |
| Seed atau environment gagal | Demo terhenti atau angka tidak konsisten. | Clean setup, migration test, seed validation query, backup screenshot/video. | CI, health check, reproducible environment, dan integration test. |
| Perbandingan before/after disalahartikan | Juri dapat menganggap angka simulasi sebagai dampak aktual. | Tampilkan numerator/denominator, label `simulasi/asumsi`, dan `Belum tersedia` jika tidak ada after event. | Jalankan eksperimen dengan cohort, baseline, periode, dan analisis yang disetujui. |

## 5. Checklist Persiapan Demo dan Presentasi

### 5.1 Environment dan Data

- [ ] Python, FastAPI, React, Tailwind CSS, dan PostgreSQL tersedia di laptop presentasi.
- [ ] Migration dapat berjalan dari database kosong.
- [ ] Seed berhasil dimuat tanpa data duplikat.
- [ ] Query validasi menghasilkan 100/42/9/7/5/3.
- [ ] `CASE-006`, `CASE-005`, dan `CASE-008` tersedia dengan external ref APP-006, APP-005, dan APP-008 serta status yang benar.
- [ ] Semua file KTP/selfie memakai `file_ref` dummy.
- [ ] Tidak ada secret, token, nomor identitas, atau data nasabah nyata di repository.

### 5.2 Backend/API

- [ ] `GET /api/v1/applicants` mengembalikan daftar dan filter.
- [ ] `GET /api/v1/recovery-cases/{case_id}` mengembalikan detail sesuai role.
- [ ] `POST /api/v1/simulator/webhook` menerima button click dan duplicate event tetap idempotent.
- [ ] Pesan tersimpan pada `whatsapp_messages`.
- [ ] Resubmission menghasilkan `kyc_submissions` attempt baru.
- [ ] Validasi `passed` mencatat event `kyc_resubmitted` dan `kyc_approved`.
- [ ] Recovery Queue `CASE-008` masuk `recovery_cases.state=human_review` dan tercatat melalui `recovery_actions` serta `audit_logs`.
- [ ] `GET /api/v1/dashboard/funnel` mengembalikan angka seed dan definisi.
- [ ] `GET /api/v1/reports/impact` menampilkan warning simulasi.
- [ ] SSE berjalan atau fallback refresh siap digunakan.

### 5.3 Frontend/UI

- [ ] `SimulationBanner` terlihat pada semua halaman.
- [ ] Dashboard Funnel memperlihatkan install → homepage → mulai KYC → selesai → disetujui → transaksi pertama.
- [ ] CaseTable menampilkan reason code, status, priority, dan aksi.
- [ ] Detail Case menampilkan Recovery Score dengan label simulasi dan Fraud Risk internal melalui `RiskBadge internal=true`.
- [ ] FraudShieldPanel hanya terlihat sesuai role dan tidak bocor ke chat.
- [ ] WhatsApp Simulator memiliki ChatBubble, tombol resubmit, bantuan staf, dan opt-out.
- [ ] Laporan Dampak menampilkan `Belum tersedia` untuk seluruh nilai AFTER sampai event cohort hasil demo tersedia.
- [ ] Loading, empty, error, success, dan disabled state sudah diperiksa.
- [ ] Tampilan desktop dan mobile chat terbaca.

### 5.4 Skenario End-to-End

- [ ] Skenario KTP buram: `CASE-006`/APP-006 → pesan → unggah ulang → validasi → approved → funding guidance.
- [ ] Skenario approved belum funding: `CASE-005`/APP-005 → panduan pendanaan → first transaction guidance.
- [ ] Skenario `CASE-005` menampilkan applicant status `first_transaction_pending` dan recovery state `funding_guidance` secara bersamaan.
- [ ] Skenario FraudShield stub: `CASE-008`/APP-008 → `fraud_trigger_code=IDENTITY_FIELDS_INCONSISTENT` → `fraud_risk=high` internal → hold → `human_review` → staff note.
- [ ] Opt-out menghentikan follow-up otomatis.
- [ ] AI Agent dapat diganti fallback template tanpa mengubah alur.
- [ ] Tidak ada endpoint yang membutuhkan membuka database manual saat demo.

### 5.5 Presentasi Juri

- [ ] Presenter menjelaskan tantangan resmi: memulihkan KYC macet/ditolak lalu mendorong transaksi pertama.
- [ ] Presenter menyebut angka brief 100/42/9/7/5/3 dan 41% approved belum transaksi sebagai konteks brief, bukan hasil prototype baru.
- [ ] Presenter menjelaskan peran FraudShield sebagai pembeda data yang dapat diperbaiki dan indikasi yang perlu ditinjau.
- [ ] Presenter menegaskan bahwa AI Agent tidak memberi vonis fraud atau keputusan KYC final.
- [ ] Presenter menyebut WhatsApp yang dipakai adalah simulator web karena API nyata tidak tersedia.
- [ ] Timer menunjukkan demo tidak lebih dari 5 menit.
- [ ] Semua skor, threshold, rate, dan perbandingan dampak disebut simulasi/asumsi.
- [ ] Backup screenshot/video tersedia jika live demo gagal.
- [ ] Satu anggota siap menjalankan fallback manual dengan narasi yang sama.

## 6. Asumsi

- Tim terdiri dari 5 orang dengan pembagian peran pada bagian 1.
- MVP memprioritaskan klasifikasi alasan KYC, satu alur KTP buram end-to-end, WhatsApp Simulator, dan Dashboard Funnel sebelum fitur tambahan.
- FraudShield stub dengan routing dasar, `fraud_risk`, `fraud_trigger_code`, signals, dan `next_action` tersedia sejak MVP; rule lengkap, model, dan pengayaan Recovery Score dikerjakan setelah alur dasar stabil.
- Semua tabel, endpoint, status, reason code, dan role mengikuti dokumen API/database terbaru.
- `is_simulation=true` digunakan pada seluruh data dan response prototype.
- WhatsApp Business API nyata tidak tersedia; simulator web dan webhook tiruan menjadi kanal demo resmi.
- PostgreSQL menjadi persistence utama; scheduler, SSE, dan event bus dapat berjalan in-process untuk satu instance demo.
- Jika AI Agent atau SSE gagal, fallback template dan refresh/polling menjaga demo tetap berjalan.
- Threshold waktu macet, score, prioritas, batas pesan, dan target metrik bukan nilai produksi.
- Data KTP, selfie, NPWP, bank, dan identitas nyata tidak digunakan.
- Role dummy cukup untuk demo selama pendaftar, staf CS/KYC, dan admin/marketing memiliki akses berbeda.
- Fitur tambahan tidak boleh menggeser scope PRD atau dikerjakan sebelum MVP memenuhi Definition of Done.
- Pengembangan lanjutan meliputi integrasi WhatsApp Business API, governance consent, perlindungan data produksi, evaluasi model berlabel, observability, dan deployment yang lebih kuat; semuanya bukan kemampuan prototype saat ini.

## 7. Ringkasan Perubahan

| Area | Perubahan kanonik | Hasil pada `PLAN.md` |
|---|---|---|
| FraudShield MVP | Stub berbasis seed/rule harus masuk MVP | Tahap MVP mencakup stub untuk APP-008 yang mengembalikan `classification`, `fraud_trigger_code`, `fraud_risk`, `signals`, dan `next_action`. |
| FraudShield lengkap | Rule dan model lengkap dikerjakan setelah MVP | Tahap 5 hanya dimulai setelah MVP stabil dan menyempurnakan rule, Recovery Score, model, serta false-positive testing. |
| Checklist demo | Harus konsisten dengan `UI_DEMO.md` | Checklist memakai `CASE-006`, `CASE-005`, `CASE-008`, Recovery Queue, `RiskBadge internal=true`, dan alur AFTER `Belum tersedia`. |
| Kontrak filter UI | Mengikuti `GET /api/v1/applicants` | Daftar kasus direncanakan memakai filter `priority`, `fraud_risk`, dan `recovery_state`. |
| Status | Bedakan hasil routing dan state case | `needs_human_review` digunakan sebagai `next_action`; `human_review` digunakan sebagai `recovery_cases.state`. |
| Meta Business Agent | Pemetaan prototype harus eksplisit | Kalimat pemetaan Meta Business Agent dipertahankan pada bagian awal dokumen. |

