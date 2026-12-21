# Product Requirements Document (PRD)

## SIM Recovery Agent dengan Modul FraudShield

**Hackathon:** Martech Hackathon (1Engage x Meta)  
**Perusahaan:** SIMinvest, aplikasi investasi ritel digital milik Sinar Mas Sekuritas  
**Status:** Prototype hackathon  
**Platform demo:** Web prototype dengan simulator chat WhatsApp  
**Data:** Data pendaftar, risk score, threshold, dan dampak di luar angka brief adalah data simulasi/asumsi.

### Glossary Status Kanonik

| Istilah | Makna kanonik |
|---|---|
| `kyc_approved` | Funnel event/status applicant, bukan state recovery. |
| `funding_guidance` | State recovery setelah applicant menerima event/status `kyc_approved`. |
| `needs_more_information` | Classification internal ketika data belum cukup; bukan state recovery dan bukan `next_action`. |
| `needs_human_review` | Nilai kanonik `next_action` dari classifier atau FraudShield untuk routing ke staf. |
| `human_review` | Hanya nilai `recovery_cases.state` setelah case diarahkan ke Recovery Queue/staf. |
| `fraud_trigger_code` | Kode sinyal FraudShield; bukan `reason_code`. |
| Eskalasi | `recovery_cases.state='human_review'` + `recovery_actions` + `audit_logs`; halaman staf disebut Recovery Queue. |

## 1. Ringkasan Project

### Latar Belakang Masalah

SIMinvest memperoleh pendaftar melalui iklan digital dengan pelanggan utama investor ritel pemula, terutama Gen Z dan Milenial, yang mobile-first. Berdasarkan brief bisnis, dari 100 install dengan biaya sekitar Rp500.000:

- 42 pengguna sampai ke homepage;
- 9 pengguna mulai KYC;
- 7 pengguna menyelesaikan KYC;
- 5 pengguna lolos approval; dan
- 3 pengguna melakukan transaksi pertama.

Dengan funnel tersebut, CAC menjadi sekitar Rp166.000 atau lebih per pengguna yang bertransaksi. Brief juga menyebutkan bahwa 41% pengguna yang sudah disetujui tidak pernah melakukan transaksi pertama. Selain itu, 25% KYC yang selesai gagal karena data yang masih mungkin diperbaiki, seperti KTP/selfie buram atau NPWP dan informasi bank yang tidak cocok, tetapi belum tersedia alur pemulihan yang jelas.

Masalah utama yang ingin diselesaikan adalah:

1. Pendaftar berhenti di tengah proses KYC atau tidak mengetahui tindakan perbaikan yang dibutuhkan.
2. Pendaftar yang datanya ditolak tidak memperoleh panduan pemulihan yang personal dan mudah diikuti.
3. Sistem perlu membedakan kesalahan data yang dapat diperbaiki dari indikasi pemalsuan identitas sebelum memberikan panduan lanjutan.
4. Pengguna yang sudah disetujui masih ragu melakukan pendanaan dan transaksi pertama.
5. Tim CS/KYC dan marketing membutuhkan visibilitas funnel, status pemulihan, dan hasil intervensi.

### Solusi yang Diusulkan

SIM Recovery Agent adalah agen AI berbasis WhatsApp yang disimulasikan melalui antarmuka chat web. Agen ini:

1. mendeteksi pendaftar yang macet atau ditolak pada tahapan KYC;
2. mengklasifikasi alasan macet/ditolak;
3. menjalankan modul FraudShield untuk membedakan kesalahan data biasa dari indikasi pemalsuan identitas;
4. mengirim pesan personal dan memandu perbaikan data;
5. memandu pengguna yang sudah disetujui menuju pendanaan dan transaksi pertama; dan
6. mengeskalasi kasus yang berisiko atau tidak terselesaikan ke staf manusia.

Dashboard internal menampilkan funnel KYC, Recovery Queue, state recovery, serta ringkasan hasil pemulihan. Seluruh data pada prototype adalah data dummy.

### Tujuan Produk

- Membuat alur pemulihan KYC yang jelas bagi pendaftar yang macet atau ditolak.
- Membantu pendaftar yang memenuhi syarat memperbaiki data tanpa harus menebak langkah berikutnya.
- Menyediakan pemeriksaan FraudShield sebelum agen memberi panduan yang lebih lanjut.
- Mengurangi kebingungan pengguna yang sudah disetujui sebelum pendanaan dan transaksi pertama.
- Membantu staf manusia memprioritaskan kasus yang memerlukan pemeriksaan atau bantuan manual.
- Menunjukkan hubungan antara intervensi pemulihan dan funnel dalam satu dashboard demo.

### Value Proposition

| Pihak | Nilai yang ditawarkan |
|---|---|
| Pendaftar | Panduan personal, langkah perbaikan yang jelas, dan jalur bantuan manusia ketika diperlukan. |
| Staf CS/KYC | Recovery Queue berisi kasus terklasifikasi, konteks alasan, dan sinyal FraudShield untuk membantu prioritas. |
| Admin/marketing | Visibilitas funnel KYC sampai transaksi pertama dan ringkasan hasil intervensi. |
| SIMinvest | Prototype alur recovery yang menghubungkan re-engagement, pemeriksaan risiko, dan aktivasi pengguna. |

### Alur Utama Prototype

```text
Data pendaftar masuk
        ↓
Deteksi status: macet / ditolak / disetujui tetapi belum bertransaksi
        ↓
Klasifikasi alasan KYC
        ↓
FraudShield memeriksa sinyal risiko
        ├─ Kesalahan data biasa → Agen memberi panduan perbaikan
        ├─ Perlu peninjauan → Recovery Queue (`human_review`) untuk staf CS/KYC
        └─ Disetujui → Agen memandu pendanaan dan transaksi pertama
        ↓
Status, percakapan, aksi, dan hasil tersimpan
        ↓
Dashboard funnel dan laporan dampak simulasi
```

## 2. Metrik Keberhasilan

Angka pada brief digunakan apa adanya. Target berikut belum berasal dari baseline produksi dan harus diperlakukan sebagai **simulasi/asumsi** untuk kebutuhan prototype. Prototype menampilkan metrik deskriptif dari data dummy, bukan bukti dampak bisnis nyata.

| Metrik | Definisi prototype | Target simulasi/asumsi untuk demo |
|---|---|---|
| KYC completion rate | Jumlah pendaftar yang menyelesaikan KYC dibagi jumlah pendaftar yang memulai KYC. | Menunjukkan peningkatan dibanding baseline dummy yang disiapkan tim; nilai target numerik ditetapkan setelah seed data tersedia. |
| Recovery rate pendaftar yang ditolak | Jumlah pendaftar ditolak yang menyelesaikan tindakan pemulihan dibagi jumlah pendaftar ditolak yang masuk alur recovery. | Menunjukkan bahwa sebagian kasus yang dapat diperbaiki berhasil diarahkan sampai status KYC diperbarui; target numerik bersifat simulasi. |
| First-transaction rate pengguna yang disetujui | Jumlah pengguna disetujui yang melakukan transaksi pertama dibagi jumlah pengguna disetujui yang masuk cohort pengukuran. | Menunjukkan kenaikan terhadap angka brief bahwa 41% pengguna disetujui tidak pernah transaksi pertama; target numerik bersifat simulasi dan bukan proyeksi. |
| CAC per pengguna bertransaksi | Biaya akuisisi yang digunakan pada skenario dibagi jumlah pengguna yang melakukan transaksi pertama. | Menunjukkan arah penurunan dari sekitar Rp166.000+ per pengguna bertransaksi pada funnel brief; tidak boleh dipresentasikan sebagai hasil aktual. |

### Aturan Pengukuran Prototype

- Setiap cohort memiliki label `simulasi` dan rentang waktu demo.
- Pengguna tidak boleh dihitung pulih hanya karena menerima pesan; recovery memerlukan event yang didefinisikan, misalnya mengirim ulang data atau berpindah ke status KYC selesai.
- Transaksi pertama harus dibedakan dari event pendanaan atau simulasi klik biasa.
- Dashboard harus menampilkan jumlah pembagi dan pembilang agar metrik tidak menyesatkan.
- Hasil prototype tidak digunakan untuk menyimpulkan performa model, efektivitas campaign produksi, atau besaran penghematan CAC.

## 3. User & Peran

| Peran | Kebutuhan | Pain point yang ditangani |
|---|---|---|
| Pendaftar / calon investor | Mengetahui alasan KYC macet/ditolak, memperbaiki data, mendapatkan bantuan, dan memahami langkah menuju transaksi pertama. | KYC multi-langkah, unggahan buruk, instruksi tidak jelas, dan ragu mendanai transaksi pertama. |
| Staf CS/KYC | Melihat Recovery Queue, memahami alasan dan sinyal risiko, mengambil alih percakapan, serta mencatat hasil penanganan. | Kasus tersebar, prioritas tidak jelas, dan risiko salah memberi panduan pada kasus yang mengindikasikan pemalsuan identitas. |
| Admin/marketing | Melihat funnel, cohort, status recovery, dan ringkasan dampak intervensi. | Sulit menghubungkan drop-off, pesan recovery, approval, dan transaksi pertama. |

### Batas Akses Prototype

| Kemampuan | Pendaftar | Staf CS/KYC | Admin/marketing |
|---|:---:|:---:|:---:|
| Melihat percakapan sendiri | ✓ | — | — |
| Menerima panduan pemulihan | ✓ | — | — |
| Mengambil alih percakapan | — | ✓ | — |
| Melihat Recovery Queue dan detail kasus | — | ✓ | ✓ |
| Melihat sinyal FraudShield | — | ✓ | Terbatas/ringkasan |
| Melihat dashboard funnel dan laporan | Ringkasan sendiri | ✓ | ✓ |
| Mengubah status kasus | Aksi yang tersedia bagi pengguna | ✓ | ✓ sesuai simulasi |

## 4. Fitur & User Stories

### 4.1 Deteksi Pendaftar Macet atau Ditolak dan Klasifikasi Alasan

**User story:** Sebagai staf CS/KYC, saya ingin melihat pendaftar yang macet atau ditolak beserta klasifikasi alasannya agar saya dapat memprioritaskan tindakan pemulihan yang tepat.

Acceptance criteria:

- [ ] Sistem menampilkan status pendaftar: `kyc_started`, `kyc_stuck`, `kyc_rejected`, `kyc_approved`, atau `first_transaction_pending`.
- [ ] Sistem mengklasifikasi alasan simulasi, minimal: KTP/selfie buram, NPWP tidak cocok, informasi bank tidak cocok, data belum lengkap, dan tidak ada aktivitas lanjutan.
- [ ] Setiap klasifikasi menyimpan sumber data atau event yang mendasarinya.
- [ ] Staf dapat memfilter Recovery Queue berdasarkan status dan alasan.
- [ ] Jika alasan tidak cukup jelas, classifier menghasilkan `classification=needs_more_information` dan `next_action=needs_human_review`, bukan menebak.
- [ ] Data pendaftar yang tampil pada dashboard diberi label `Data simulasi`.

Contoh objek klasifikasi:

```json
{
  "applicant_id": "APP-001",
  "status": "kyc_rejected",
  "reason_code": "SELFIE_BLURRY",
  "reason_label": "Foto selfie kurang jelas",
  "source": "simulated_kyc_submission",
  "next_action": "request_resubmission",
  "is_simulation": true
}
```

### 4.2 Pesan WhatsApp Personal dan Panduan Perbaikan Data

**User story:** Sebagai pendaftar, saya ingin menerima pesan WhatsApp yang personal dan langkah perbaikan yang jelas agar saya dapat melanjutkan KYC tanpa kebingungan.

Acceptance criteria:

- [ ] Simulator chat menampilkan pesan yang menyebut konteks pengguna secara wajar, tanpa mengekspos data identitas lengkap.
- [ ] Agen menjelaskan alasan pemulihan dalam bahasa sederhana dan tidak menyalahkan pengguna.
- [ ] Agen memberikan langkah berikutnya yang spesifik untuk alasan yang diklasifikasikan.
- [ ] Agen menyediakan pilihan untuk mencoba lagi, meminta bantuan, atau berhenti menerima pesan.
- [ ] Agen tidak menyatakan bahwa pengguna pasti melakukan fraud.
- [ ] Setiap pesan dan respons pengguna tersimpan dengan timestamp dan status simulasi.
- [ ] Kanal WhatsApp nyata tidak diperlukan; antarmuka web menjadi pengganti selama hackathon.

### 4.3 Modul FraudShield

**User story:** Sebagai staf CS/KYC, saya ingin melihat apakah kasus lebih menyerupai kesalahan data biasa atau memiliki indikasi pemalsuan identitas agar panduan dan eskalasi tidak diberikan secara sembarangan.

Acceptance criteria:

- [ ] FraudShield menerima sinyal simulasi dari hasil KYC, konsistensi data, pengulangan pengiriman, dan konteks perangkat bila tersedia.
- [ ] Sistem membedakan minimal dua keluaran: `correctable_data_issue` dan `possible_identity_fraud_indicator`.
- [ ] FraudShield mengembalikan `classification`, `signals`, `fraud_risk` (`low`, `medium`, atau `high`), `fraud_trigger_code`, dan `next_action`.
- [ ] Kasus yang memiliki sinyal risiko tidak otomatis dinyatakan fraud.
- [ ] Kasus dengan sinyal risiko menghasilkan `next_action=needs_human_review`; jika diarahkan ke staf, `recovery_cases.state` menjadi `human_review` dan aksi/audit tercatat.
- [ ] Detail kasus menampilkan alasan dan sumber sinyal yang dapat dibaca staf.
- [ ] Jika modul atau AI Agent gagal, rule-based fallback menghasilkan `classification=needs_more_information` dan `next_action=needs_human_review`; jika diarahkan ke staf, case memakai `recovery_cases.state=human_review`.
- [ ] Risk score dan ambang hanya ditampilkan sebagai **simulasi/asumsi**, bukan probabilitas atau standar produksi.

Pseudocode alur FraudShield:

```text
function assess_kyc_case(applicant, kyc_submission, context):
    signals = evaluate_consistency_rules(applicant, kyc_submission, context)
    fraud_trigger_code = first_fraud_trigger(signals)
    fraud_risk = classify_fraud_risk(signals)  # low/medium/high, simulasi

    if signals menunjukkan data buram / data tidak cocok
       dan tidak ada sinyal identitas yang mengkhawatirkan:
        classification = "correctable_data_issue"
        next_action = "guided_resubmission"
    else if signals menunjukkan pola yang perlu ditinjau:
        classification = "possible_identity_fraud_indicator"
        next_action = "needs_human_review"
    else:
        classification = "needs_more_information"
        next_action = "needs_human_review"

    return {
        "classification": classification,
        "fraud_trigger_code": fraud_trigger_code,
        "fraud_risk": fraud_risk,
        "signals": signals,
        "next_action": next_action,
        "is_simulation": true
    }
```

### 4.4 Panduan Pendanaan dan Transaksi Pertama

**User story:** Sebagai pengguna yang sudah disetujui, saya ingin mendapatkan panduan bertahap menuju pendanaan dan transaksi pertama agar saya memahami langkah berikutnya dengan percaya diri.

Acceptance criteria:

- [ ] Agen hanya menawarkan alur ini setelah event/status applicant `kyc_approved`; state recovery berikutnya adalah `funding_guidance`.
- [ ] Agen menjelaskan langkah pendanaan dan transaksi pertama dalam urutan yang mudah diikuti.
- [ ] Agen menampilkan tautan atau tombol simulasi ke langkah berikutnya, bukan menjalankan transaksi finansial nyata.
- [ ] Agen memberi kesempatan kepada pengguna untuk bertanya atau meminta bantuan staf.
- [ ] Status berubah hanya berdasarkan event simulasi yang tercatat, bukan berdasarkan asumsi bahwa pengguna telah bertransaksi.
- [ ] Dashboard dapat membedakan event/status applicant `kyc_approved`, recovery state `funding_guidance`, `funding_started`, dan `first_transaction_completed`.

### 4.5 Eskalasi ke Staf Manusia

**User story:** Sebagai pendaftar atau staf CS/KYC, saya ingin memindahkan percakapan ke manusia ketika kasus tidak jelas, berisiko, atau diminta pengguna agar masalah dapat ditangani dengan tepat melalui Recovery Queue.

Dalam PRD ini, eskalasi bukan tabel atau modul terpisah. Eskalasi direpresentasikan oleh `recovery_cases.state='human_review'`, pencatatan `recovery_actions`, dan `audit_logs`.

Acceptance criteria:

- [ ] Pengguna dapat memilih bantuan manusia dari simulator chat.
- [ ] Sistem otomatis membuat `recovery_action` dan mengubah `recovery_cases.state` menjadi `human_review` untuk klasifikasi `possible_identity_fraud_indicator` atau kondisi dengan `next_action=needs_human_review`.
- [ ] Recovery Queue menampilkan prioritas simulasi, alasan, ringkasan percakapan, dan tindakan yang sudah dilakukan agen.
- [ ] Staf dapat mengambil alih, mengirim respons, meminta data tambahan, atau menutup kasus dengan catatan.
- [ ] Catatan internal staf tidak terlihat oleh pendaftar.
- [ ] Semua perubahan status dan aktor dicatat dalam audit trail prototype.

Contoh status kasus:

```text
detected → agent_contacted → guided_resubmission
                         ├→ human_review → resolved
                         └→ opted_out
```

### 4.6 Dashboard Funnel dan Laporan Dampak

**User story:** Sebagai admin/marketing, saya ingin melihat funnel KYC, status recovery, dan transisi ke transaksi pertama agar saya dapat mengevaluasi alur pemulihan pada data simulasi.

Acceptance criteria:

- [ ] Dashboard menampilkan tahapan install, homepage, KYC started, KYC completed, KYC approved, dan first transaction menggunakan seed data atau event simulasi.
- [ ] Dashboard menampilkan jumlah pengguna pada setiap tahap dan definisi metriknya.
- [ ] Dashboard menampilkan Recovery Queue berdasarkan status dan alasan.
- [ ] Dashboard menampilkan recovery rate dan first-transaction rate dengan label `simulasi/asumsi`.
- [ ] Dashboard dapat memfilter rentang waktu, alasan KYC, `fraud_risk`, dan `recovery_state`.
- [ ] Laporan tidak menyajikan proyeksi dampak sebagai hasil aktual.
- [ ] Data kosong, error, dan data yang tidak lengkap memiliki tampilan yang jelas.

Contoh query agregasi simulasi:

```sql
SELECT
    COUNT(DISTINCT applicant_id) FILTER (WHERE event_name = 'kyc_started') AS kyc_started,
    COUNT(DISTINCT applicant_id) FILTER (WHERE event_name = 'kyc_completed') AS kyc_completed,
    COUNT(DISTINCT applicant_id) FILTER (WHERE event_name = 'kyc_approved') AS kyc_approved,
    COUNT(DISTINCT applicant_id) FILTER (WHERE event_name = 'first_transaction_completed')
        AS first_transaction_completed
FROM funnel_events
WHERE cohort_label = 'simulation';
```

## 5. Kepatuhan & Privasi

Bagian ini adalah **asumsi produk yang perlu diverifikasi** dengan pemilik proses, tim legal/compliance, keamanan informasi, dan kebijakan WhatsApp Business sebelum ada implementasi nyata. PRD ini tidak mengklaim kepatuhan terhadap regulasi atau kebijakan tertentu.

### Persetujuan dan Opt-in/Opt-out

- Pengguna harus menerima informasi yang jelas mengenai tujuan pesan recovery dan menyatakan persetujuan sebelum dihubungi melalui WhatsApp nyata.
- Prototype menampilkan status persetujuan sebagai data simulasi dan tidak menggantikan mekanisme consent produksi.
- Pengguna harus dapat memilih berhenti menerima pesan atau meminta bantuan manusia.
- Setelah opt-out, sistem simulasi tidak boleh mengirim pesan recovery lanjutan, kecuali ada dasar proses yang telah diverifikasi oleh pemilik kepatuhan.
- Mekanisme template message, kategori pesan, dan aturan komunikasi WhatsApp perlu diverifikasi sebelum integrasi Business API.

### Perlindungan Data KTP dan Selfie

- Prototype menggunakan data dummy; KTP dan selfie nyata tidak boleh dimasukkan ke lingkungan hackathon.
- UI dan pesan tidak menampilkan nomor identitas lengkap, gambar mentah, atau informasi bank lengkap jika tidak diperlukan untuk demo.
- Data yang ditampilkan kepada agen harus diminimalkan sesuai kebutuhan tindakan.
- Akses data KYC dan sinyal FraudShield dibatasi menurut peran.
- Penyimpanan, enkripsi, retensi, penghapusan, logging akses, dan pemrosesan data nyata perlu ditentukan serta diverifikasi sebelum produksi.
- Prompt AI tidak boleh mengirim data identitas nyata ke penyedia model tanpa persetujuan dan penilaian keamanan yang sesuai.

### Batas Frekuensi Pesan

- Prototype menyediakan konfigurasi batas frekuensi sebagai parameter simulasi, bukan kebijakan final.
- Agen tidak boleh mengirim pesan berulang tanpa event baru atau tindakan pengguna.
- Sistem perlu menghentikan atau menjeda pesan ketika pengguna opt-out, meminta manusia, atau kasus masuk antrean manual.
- Batas frekuensi, jam pengiriman, retry, dan penanganan pesan gagal harus diverifikasi dengan kebijakan bisnis serta kebijakan WhatsApp Business.

### Prinsip Respons Aman

- Gunakan istilah “indikasi”, “data perlu diperbaiki”, atau “perlu ditinjau”, bukan vonis fraud.
- Jangan meminta pengguna mengirim rahasia akun, PIN, password, atau kode keamanan melalui chat.
- Jangan menjanjikan approval atau transaksi berhasil sebelum event resmi tercatat.
- Tampilkan disclaimer bahwa skor, klasifikasi, dan hasil demo adalah simulasi.

## 6. Di Luar Cakupan (Out of Scope)

- Integrasi WhatsApp Business API nyata atau pengiriman pesan ke pengguna nyata.
- Penggunaan KTP, selfie, NPWP, data rekening, data perangkat, atau data nasabah nyata.
- Keputusan final KYC, approval rekening, atau keputusan fraud otomatis untuk produksi.
- Penentuan atau klaim kepatuhan terhadap regulasi, kebijakan WhatsApp, atau sertifikasi keamanan tertentu.
- Transaksi finansial nyata, pendanaan nyata, payment gateway, atau integrasi sistem investasi.
- Verifikasi biometrik, OCR produksi, face matching, liveness detection, dan pemeriksaan identitas produksi.
- Pelatihan model fraud skala produksi, pengukuran precision/recall pada data berlabel nyata, dan jaminan tidak adanya false positive.
- Pengiriman pesan massal, campaign optimization otomatis, atau penargetan iklan produksi.
- Autentikasi enterprise, single sign-on, multi-factor authentication produksi, dan manajemen consent terintegrasi.
- High availability, multi-region, disaster recovery, message broker produksi, dan SLA real-time produksi.
- Keputusan hukum, investigasi forensik, pelaporan pihak eksternal, atau pemblokiran pengguna secara permanen.
- Integrasi CRM, KYC provider, core brokerage, bank, atau customer data platform produksi.
- Fitur yang tidak diperlukan untuk alur demo pemulihan KYC sampai transaksi pertama.

## 7. Asumsi

- SIMinvest adalah platform nyata; seluruh pendaftar, percakapan, hasil KYC, skor, dan transaksi pada prototype adalah data dummy.
- Akses WhatsApp Business API nyata tidak tersedia selama hackathon, sehingga percakapan disimulasikan melalui UI web.
- “Real-time” berarti status dan respons terlihat segera dalam satu alur aplikasi prototype, bukan SLA produksi.
- Tim menggunakan Python + FastAPI, machine learning sederhana, rule-based detection, AI Agent, React + Tailwind CSS, dan PostgreSQL.
- FraudShield berfungsi sebagai modul pemeriksaan risiko dan dukungan keputusan; modul ini tidak memberikan vonis fraud otomatis.
- Recovery Score, threshold, prioritas Recovery Queue, batas frekuensi pesan, dan target metrik yang tidak berasal dari brief adalah simulasi/asumsi.
- Data seed menyediakan contoh pendaftar macet, pendaftar ditolak karena data yang dapat diperbaiki, kasus yang perlu ditinjau, dan pengguna yang disetujui tetapi belum bertransaksi.
- Klasifikasi alasan dapat berasal dari event simulasi KYC atau input terkontrol pada simulator; integrasi KYC provider nyata tidak dilakukan.
- Jika AI Agent tidak tersedia, template berbasis rule digunakan sebagai fallback.
- Jika sinyal tidak cukup untuk membedakan kesalahan data dan indikasi pemalsuan, sistem mengeskalasi atau meminta peninjauan manusia.
- Role prototype minimal adalah pendaftar, staf CS/KYC, dan admin/marketing dengan akses yang berbeda.
- Persetujuan, opt-out, perlindungan data, retensi, batas frekuensi, dan kebijakan WhatsApp nyata harus diverifikasi sebelum perluasan scope.
- Dashboard menghitung metrik dari event simulasi yang tersimpan dan menampilkan definisi pembilang serta pembagi.
- Prototype tidak cukup untuk menyimpulkan penurunan CAC, peningkatan conversion, atau efektivitas AI pada populasi nyata.
- Prioritas hackathon adalah alur end-to-end yang dapat didemokan oleh tim 5 orang: deteksi → chat personal → FraudShield → recovery/Recovery Queue → dashboard.

## 8. Poin Presentasi Juri

### Pemetaan Fitur ke Tantangan Resmi dan Temuan Brief

| Fitur | Tantangan resmi yang dijawab | Temuan brief yang ditangani |
|---|---|---|
| Deteksi pendaftar macet/ditolak | Menemukan pendaftar KYC yang belum selesai atau datanya ditolak. | Funnel menyusut dari 9 yang mulai KYC menjadi 7 yang selesai; KYC multi-langkah menyebabkan drop-off. |
| Klasifikasi alasan KYC | Menentukan intervensi yang relevan, bukan mengirim pesan generik. | 25% KYC selesai gagal karena masalah yang dapat diperbaiki seperti KTP/selfie buram atau ketidakcocokan data. |
| Pesan personal melalui simulator WhatsApp | Memakai Meta Business Agent berbasis AI untuk menghubungi dan memandu pengguna. | Pengguna mobile-first membutuhkan instruksi singkat, personal, dan mudah ditindaklanjuti. |
| Modul FraudShield | Membedakan kesalahan data biasa dari indikasi pemalsuan identitas. | Alur recovery perlu tetap aman agar panduan perbaikan tidak diberikan secara sembarangan pada kasus berisiko. |
| Panduan perbaikan data | Memulihkan pendaftar yang datanya ditolak dan membantu mereka kembali ke funnel. | Belum ada alur pemulihan untuk unggahan buruk atau data yang tidak cocok. |
| Panduan pendanaan dan transaksi pertama | Memandu pengguna approved menuju transaksi pertama. | 41% pengguna yang sudah disetujui tidak pernah transaksi pertama. |
| Eskalasi ke staf manusia | Menyediakan bantuan ketika agen tidak cukup atau kasus perlu ditinjau. | Kasus KYC ambigu dan indikasi pemalsuan memerlukan kontrol manusia. |
| Dashboard funnel dan laporan | Mengukur hasil pemulihan dan memberi visibilitas operasional. | CAC sekitar Rp166.000+ per pengguna bertransaksi dan kebocoran funnel perlu dipahami melalui data. |

### Keunggulan dan Diferensiasi

1. **Menghubungkan recovery dan activation.** Alur tidak berhenti setelah KYC berhasil; pengguna yang disetujui juga dipandu menuju pendanaan dan transaksi pertama.
2. **Fraud-aware recovery.** Panduan perbaikan tidak diberikan secara buta. FraudShield memisahkan masalah data yang dapat diperbaiki dari indikasi yang perlu ditinjau manusia.
3. **Human-in-the-loop.** Agen mempercepat komunikasi, tetapi staf tetap memegang peran penting untuk kasus berisiko, ambigu, atau diminta pengguna.
4. **Explainable dan dapat diaudit.** Alasan klasifikasi, pesan, respons, eskalasi, dan perubahan status disimpan agar alurnya dapat ditelusuri pada level prototype.
5. **Terukur dalam satu funnel.** Dashboard memperlihatkan hubungan antara KYC, recovery, approval, dan transaksi pertama tanpa mengklaim hasil produksi.
6. **Realistis untuk hackathon.** Simulator chat web memungkinkan tim mendemokan konsep Meta Business Agent tanpa bergantung pada akses WhatsApp Business API nyata.

### Narasi Presentasi Singkat

> SIM Recovery Agent membantu SIMinvest memulihkan pendaftar KYC yang macet atau ditolak melalui agen AI di WhatsApp yang kami simulasikan di web. Agen mengklasifikasi alasan, lalu FraudShield memastikan apakah kasusnya tampak seperti kesalahan data yang dapat diperbaiki atau perlu ditinjau manusia. Setelah KYC disetujui, agen melanjutkan panduan sampai pendanaan dan transaksi pertama. Dashboard menunjukkan funnel dan hasil recovery. Semua data, skor, threshold, serta target dampak dalam prototype ini adalah simulasi; integrasi WhatsApp dan keputusan KYC produksi tetap memerlukan verifikasi dan pengembangan lanjutan.

## 9. Ringkasan Perubahan

| Area | Perubahan kanonik | Hasil pada `PRD.md` |
|---|---|---|
| Glossary status | Pisahkan `needs_human_review` dan `human_review` | `needs_human_review` adalah hasil classification/`next_action`; `human_review` adalah `recovery_cases.state` setelah case diarahkan ke Recovery Queue/staf. |
| `needs_more_information` | Classification internal dipisahkan dari routing staf | PRD menjelaskan `classification=needs_more_information` dan `next_action=needs_human_review`; state `human_review` hanya dipakai setelah eskalasi. |
| Status approval | Pisahkan `kyc_approved` dan `funding_guidance` | `kyc_approved` diperlakukan sebagai funnel event/status applicant; `funding_guidance` adalah state recovery berikutnya. |
| Istilah eskalasi | Tidak ada tabel/modul `escalations` terpisah | Eskalasi dijelaskan sebagai `recovery_cases.state='human_review'` + `recovery_actions` + `audit_logs`, dengan UI bernama Recovery Queue. |
| Kontrak FraudShield | Output wajib memuat `fraud_risk` dan `fraud_trigger_code` | User story, acceptance criteria, dan pseudocode menggunakan `classification`, `fraud_trigger_code`, `fraud_risk`, `signals`, dan `next_action`. |
| Sumber data funnel | Event funnel menjadi sumber metrik | Contoh query menggunakan `funnel_events` dan `event_name`, bukan tabel event lama. |
| Pemetaan teknis | Istilah PRD mengikuti dokumen teknis | Contoh pseudocode memakai `kyc_submissions`, `needs_human_review`, dan `funding_guidance` secara konsisten. |

