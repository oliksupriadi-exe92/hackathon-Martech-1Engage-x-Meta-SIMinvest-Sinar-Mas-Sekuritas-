# UI & Demo Guide

## SIM Recovery Agent dengan Modul FraudShield

**Stack UI:** React + Tailwind CSS  
**Kanal demo:** WhatsApp Simulator berbasis web  
**Peran UI:** pendaftar, staf CS/KYC, admin/marketing  
**Data:** Semua pendaftar, skor, status, metrik, dan perbandingan dampak adalah data dummy atau simulasi/asumsi.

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

Dokumen ini menjelaskan halaman, komponen, gaya visual, dan urutan demo yang konsisten dengan [PRD.md](PRD.md), [ARCHITECTURE.md](ARCHITECTURE.md), [DETECTION.md](DETECTION.md), dan [API_DATABASE.md](API_DATABASE.md).

## 1. Desain UI React + Tailwind

### 1.1 Prinsip UI

- **Jelas:** pengguna selalu melihat alasan, langkah berikutnya, dan status saat ini.
- **Aman:** Fraud Risk dan sinyal internal hanya terlihat oleh staf sesuai role; pengguna melihat pesan netral.
- **Dapat ditelusuri:** detail kasus menyediakan timeline event, pesan, validasi, dan eskalasi.
- **Simulasi terlihat:** semua halaman menampilkan `Data simulasi`.
- **Mobile-first untuk chat:** WhatsApp Simulator menyerupai tampilan chat yang mudah digunakan pada layar sempit.
- **Data tidak berlebihan:** nomor identitas, file KTP/selfie, dan informasi bank lengkap tidak ditampilkan.
- **State lengkap:** setiap halaman memiliki loading, empty, error, success, dan disabled state.

### 1.2 Shell Aplikasi

Semua halaman menggunakan `AppLayout` dengan sidebar desktop dan navigasi ringkas pada layar kecil.

```text
+--------------------------------------------------------------------------------+
| SIM Recovery Agent        [Data simulasi]        Role: CS/KYC ▼     [Bantuan]  |
+----------------------+---------------------------------------------------------+
| Dashboard Funnel     |                                                         |
| Kasus Recovery       |                 Konten halaman aktif                    |
| WhatsApp Simulator   |                                                         |
| Recovery Queue       |                                                         |
| Laporan Dampak       |                                                         |
+----------------------+---------------------------------------------------------+
```

Navigasi yang terlihat bergantung pada role:

| Halaman | Pendaftar | Staf CS/KYC | Admin/marketing |
|---|:---:|:---:|:---:|
| Dashboard Funnel | Ringkasan terbatas | ✓ | ✓ |
| Daftar Kasus Recovery | — | ✓ | ✓ |
| Detail Kasus | Kasus sendiri | ✓ | ✓ ringkasan |
| WhatsApp Simulator | ✓ | ✓ sebagai preview/take-over | Preview |
| Recovery Queue | — | ✓ | ✓ ringkasan |
| Laporan Dampak | — | ✓ | ✓ |

### 1.3 Dashboard Funnel

**Tujuan:** Menunjukkan aliran pendaftar dari install sampai transaksi pertama, status recovery, dan ringkasan antrean.

**Endpoint:** `GET /api/v1/dashboard/funnel`, `GET /api/v1/reports/impact`.

**Komponen utama:** `FunnelChart`, `FunnelStageCard`, `ImpactCard`, `RecoveryQueueSummary`, `SimulationBanner`, `DateRangeFilter`.

```text
+--------------------------------------------------------------------------------+
| Dashboard Funnel                         [Data simulasi] [01 Jan—31 Jan ▼]    |
+--------------------------------------------------------------------------------+
| 100 Install       42 Homepage       9 Mulai KYC       7 Selesai       5 Approved|
|     ██████████         ████              █                 █             █       |
|                                                   3 Transaksi pertama           |
|                                                        █                       |
+--------------------------------------------------------------------------------+
| KYC completion       Recovery ditolak       First transaction      CAC/user    |
| 7 / 9 = 77,78%       1 / 2 = 50%*          3 / 5 = 60%*          Rp166.667*   |
| *deskriptif simulasi  *seed simulasi        *deskriptif simulasi  *brief/simulasi|
+--------------------------------------------------------------------------------+
| Status Recovery                         | Recovery Queue                       |
| KTP buram              1                 | P0  0    P1  2    P2  1    P3  2    |
| NPWP tidak cocok       1                 | [Buka Recovery Queue]               |
| Approved belum funding 2                 |                                     |
+--------------------------------------------------------------------------------+
```

**Perilaku penting:**

- Nilai funnel menampilkan count, denominator, dan label simulasi.
- Klik tahap funnel membuka Daftar Kasus Recovery dengan filter yang sesuai. Setiap baris menyimpan `case_id` untuk navigasi API dan menampilkan `case_ref` sebagai ID utama yang terlihat.
- Kartu CAC hanya menampilkan perhitungan dari brief/seed; tidak menampilkan klaim penghematan aktual.
- Data kosong menampilkan pesan bahwa belum ada event pada cohort simulasi.

### 1.4 Daftar Kasus Recovery

**Tujuan:** Membantu staf CS/KYC dan admin menemukan pendaftar yang macet/ditolak atau belum bergerak menuju transaksi pertama.

**Endpoint:** `GET /api/v1/applicants?priority=P1&fraud_risk=high&recovery_state=human_review` (filter opsional; response memuat `case_id` dan `case_ref`).

**Komponen utama:** `CaseTable`, `FilterBar`, `ReasonTag`, `RecoveryStatusBadge`, `PriorityBadge`, `Pagination`, `SimulationBanner`.

```text
+--------------------------------------------------------------------------------+
| Daftar Kasus Recovery                     [Data simulasi] [Export: nonaktif]   |
+--------------------------------------------------------------------------------+
| Cari nama/APP... | Status ▼ | Reason ▼ | Recovery State ▼ | Risk ▼ | Priority ▼ | [Reset] |
+--------------------------------------------------------------------------------+
| Case Ref | External Ref | Pendaftar | Status        | Alasan          | Score | Risk | Aksi   |
| CASE-006 | APP-006      | Raka      | KYC rejected  | KTP buram       | 84    | low    | Detail |
| CASE-007 | APP-007      | Maya      | KYC rejected  | NPWP tidak cocok| 55    | medium | Detail |
| CASE-008 | APP-008      | Dito      | Human review  | Internal review | 20    | high   | Detail |
| CASE-005 | APP-005      | Applicant | first_transaction_pending | Belum funding | — | low | Detail |
+--------------------------------------------------------------------------------+
| Menampilkan 1—4 dari 4 kasus                         [<] [1] [>]              |
+--------------------------------------------------------------------------------+
```

**Catatan privasi UI:** kolom `Fraud Risk` dan sinyal rinci hanya terlihat untuk staf CS/KYC. Admin/marketing melihat ringkasan sesuai kebutuhan dashboard; pendaftar tidak melihatnya.

### 1.5 Detail Kasus Recovery

**Tujuan:** Menyatukan alasan KYC, Recovery Score, Fraud Risk internal, pesan, event, dan tindakan staf.

**Endpoint:** `GET /api/v1/recovery-cases/{case_id}`.

**Komponen utama:** `CaseHeader`, `ReasonTag`, `RecoveryScoreCard`, `RiskBadge`, `FraudShieldPanel`, `ChatTimeline`, `AuditTimeline`, `CaseActionBar`.

```text
+--------------------------------------------------------------------------------+
| ← Daftar Kasus   Detail CASE-006 / Raka                 [Data simulasi]        |
+--------------------------------------------------------------------------------+
| KYC rejected       KTP buram       Priority P2       [Guided resubmission]     |
+--------------------------------------------------------------------------------+
| Recovery Score                    | FraudShield — staf only                  |
|             84 / 100              | Fraud Risk: low                           |
|  Cocok untuk recovery terarah*    | Classification: correctable_data_issue   |
|  *skor simulasi/asumsi            | Signals: tidak ada sinyal tambahan        |
+--------------------------------------------------------------------------------+
| Alasan & tindakan berikutnya                                                     |
| Foto KTP kurang jelas → unggah ulang melalui halaman resmi SIMinvest            |
| [Kirim pesan agen] [Minta unggah ulang] [Eskalasi ke staf]                      |
+--------------------------------------------------------------------------------+
| Timeline                                                                       |
| 10:00  KYC rejected — reason KTP_BLURRY                                         |
| 10:01  FraudShield checked — low (internal)                                     |
| 10:02  Agen mengirim panduan KTP buram                                          |
| 10:05  Menunggu unggahan ulang                                                  |
+--------------------------------------------------------------------------------+
```

**Aturan tampilan:**

- `Recovery Score` selalu diberi label simulasi/asumsi.
- `Fraud Risk` diberi label “internal” dan tidak pernah masuk ke pesan pengguna.
- Timeline menggabungkan `funnel_events`, `whatsapp_messages`, `recovery_actions`, dan `audit_logs` secara kronologis.
- Catatan internal staf dibedakan secara visual dari pesan yang terlihat pengguna.

### 1.6 WhatsApp Simulator

**Tujuan:** Mendemokan pengalaman chat personal tanpa mengirim WhatsApp nyata.

**Endpoint:** `GET /api/v1/recovery-cases/{case_id}`, `POST /api/v1/simulator/webhook`, `POST /api/v1/recovery-cases/{case_id}/messages`, `POST /api/v1/applicants/{applicant_id}/kyc/resubmissions`, `POST /api/v1/kyc/submissions/{submission_id}/validate`, `POST /api/v1/recovery-cases/{case_id}/escalate`, `POST /api/v1/recovery-cases/{case_id}/decision`.

WhatsApp Simulator mengambil satu payload detail dari `GET /api/v1/recovery-cases/{case_id}` menggunakan `case_id` dari daftar applicant. UI merender field `conversation` dan daftar `messages` dari response tersebut, sementara `case_ref` dipakai pada header dan naskah demo; tidak ada endpoint percakapan terpisah.

**Komponen utama:** `ChatHeader`, `ChatBubble`, `ChatActionButtons`, `UploadSimulation`, `OptOutButton`, `HumanHelpButton`, `SimulationBanner`.

```text
+-----------------------------------------------+
| SIMinvest Recovery       [Data simulasi]      |
| CASE-006 • Raka • KYC recovery                |
+-----------------------------------------------+
|                                               |
|  SIM Recovery Agent             10:02          |
|  Foto KTP kamu belum cukup jelas.             |
|  Silakan unggah ulang melalui halaman         |
|  resmi SIMinvest.                             |
|                                               |
|                         Raka       10:04      |
|                         Unggah ulang          |
|                                               |
|  SIM Recovery Agent             10:04          |
|  [Unggah KTP dummy] [Bantuan staf]            |
|  [Berhenti menerima pesan]                    |
|                                               |
|  Catatan: jangan kirim OTP, PIN, atau         |
|  password melalui chat.                       |
+-----------------------------------------------+
| [Ketik pesan simulasi...]             [Kirim] |
+-----------------------------------------------+
```

**Perilaku demo:**

- Saat membuka simulator, frontend memuat `conversation` dan `messages` bersama detail `case_id`/`case_ref`; perubahan chat melakukan refresh detail recovery case setelah action berhasil.
- Tombol `[Unggah KTP dummy]` memanggil endpoint resubmission dengan `file_ref` dummy.
- Tombol `[Bantuan staf]` memanggil endpoint eskalasi.
- Tombol opt-out mencatat consent `opt_out` dan menghentikan follow-up otomatis.
- Setelah validasi simulasi berhasil, chat menampilkan panduan pendanaan/transaksi pertama.
- Jika AI Agent tidak tersedia, UI menampilkan template fallback tanpa error blocking.

### 1.7 Recovery Queue untuk Staf

**Tujuan:** Menampilkan kasus yang tidak boleh diproses otomatis atau membutuhkan bantuan manusia.

**Endpoint:** `GET /api/v1/applicants?recovery_state=human_review&priority=P1&fraud_risk=high`, `POST /api/v1/recovery-cases/{case_id}/messages`, `POST /api/v1/applicants/{applicant_id}/kyc/resubmissions`, `POST /api/v1/kyc/submissions/{submission_id}/validate`, `POST /api/v1/recovery-cases/{case_id}/escalate`, `POST /api/v1/recovery-cases/{case_id}/decision`.

**Komponen utama:** `RecoveryQueueTable`, `PriorityBadge`, `RiskBadge`, `ReasonTag`, `TakeOverButton`, `StaffDecisionModal`.

```text
+--------------------------------------------------------------------------------+
| Recovery Queue                           [Data simulasi] [Refresh]              |
+--------------------------------------------------------------------------------+
| Filter: [Semua priority ▼] [Belum diambil ▼] [Reason ▼]                       |
+--------------------------------------------------------------------------------+
| Prioritas | Case     | Pendaftar | Reason internal       | Risk | Umur | Aksi  |
| P1        | CASE-008 | Dito      | identity conflict    | high   | 2j   | Ambil  |
| P1        | CASE-007 | Maya      | NPWP mismatch/review | medium | 3j   | Ambil  |
+--------------------------------------------------------------------------------+
| Setelah buka detail: [Ambil alih] [Minta info] [Izinkan recovery] [Selesaikan] |
+--------------------------------------------------------------------------------+
| Catatan internal staf tidak terlihat pada WhatsApp Simulator pengguna.          |
+--------------------------------------------------------------------------------+
```

### 1.8 Laporan Dampak

**Tujuan:** Membandingkan baseline funnel brief/seed dengan cohort setelah recovery pada data simulasi.

**Endpoint:** `GET /api/v1/reports/impact`.

**Komponen utama:** `ImpactCard`, `BeforeAfterFunnel`, `MetricDefinition`, `SimulationWarning`, `FilterBar`.

```text
+--------------------------------------------------------------------------------+
| Laporan Dampak                           [Data simulasi] [Cohort: simulation]  |
+--------------------------------------------------------------------------------+
| BEFORE — brief/seed                     | AFTER — recovery cohort              |
| Install              100                | Install              Belum tersedia    |
| Homepage              42                | Homepage              Belum tersedia    |
| Mulai KYC              9                | Mulai KYC              Belum tersedia    |
| Selesai KYC             7                | Selesai KYC             Belum tersedia |
| Approved                5                | Approved                Belum tersedia |
| Transaksi pertama      3                | Transaksi pertama      Belum tersedia |
|                                         | dihitung setelah event hasil demo ada  |
+--------------------------------------------------------------------------------+
| KYC completion     | Recovery rejected | First transaction | CAC/user          |
| 77,78% → Belum tersedia | Belum tersedia → Belum tersedia | 60% → Belum tersedia | Rp166.667 → Belum tersedia |
+--------------------------------------------------------------------------------+
| Catatan: perbandingan ini hanya boleh ditampilkan jika event cohort after      |
| benar-benar tersedia. Jangan mengarang after value pada laporan produksi.      |
+--------------------------------------------------------------------------------+
```

UI harus membedakan `baseline/brief/seed` dan `recovery cohort` serta menampilkan numerator/denominator. Nilai “after” ditampilkan sebagai `Belum tersedia` sampai dihitung dari event hasil demo pada `funnel_events`.

## 2. Komponen Reusable

### 2.1 Daftar Komponen dan Props

| Komponen | Tujuan | Props utama |
|---|---|---|
| `SimulationBanner` | Menandai semua data sebagai simulasi. | `text?: string`, `variant?: "banner" \| "inline"`. |
| `FunnelChart` | Menampilkan tahapan install sampai transaksi pertama. | `stages: FunnelStage[]`, `showRates?: boolean`, `onStageClick?: (stage) => void`. |
| `FunnelStageCard` | Menampilkan count, denominator, dan rate satu tahap. | `name`, `count`, `valueState`, `denominator`, `rate`, `isSimulation`. |
| `CaseTable` | Tabel daftar recovery case/applicant. | `rows`, `columns`, `loading`, `empty`, `onRowClick`, `role`. |
| `CaseRow` | Menampilkan satu baris case dengan `case_id` untuk navigasi dan `case_ref` untuk tampilan. | `caseId`, `caseRef`, `applicantId`, `firstName`, `status`, `reasonCode`, `recoveryScore`, `fraudRisk`, `priority`. |
| `RecoveryStatusBadge` | Menampilkan state seperti `guided_resubmission` atau `human_review`. | `state`, `size?: "sm" \| "md"`. |
| `RiskBadge` | Menampilkan `low`, `medium`, `high` untuk staf. | `level`, `internal?: boolean`, `showLabel?: boolean`. |
| `ReasonTag` | Menampilkan alasan KYC secara ringkas. | `reasonCode`, `label`, `tone?: "info" \| "warning" \| "neutral"`. |
| `PriorityBadge` | Menampilkan prioritas `P0`–`P3`. | `priority`. |
| `RecoveryScoreCard` | Menampilkan Recovery Score 0–100. | `score`, `description`, `isSimulation: boolean`. |
| `FraudShieldPanel` | Menampilkan classification/sinyal kepada staf. | `classification`, `fraudRisk`, `signals`, `isInternal: true`. |
| `ChatBubble` | Menampilkan pesan inbound/outbound. | `direction`, `senderType`, `content`, `time`, `status`, `isInternal?: boolean`. |
| `ChatActionButtons` | Tombol action terkontrol pada simulator. | `actions`, `disabled`, `onAction`, `showOptOut`. |
| `UploadSimulation` | Upload referensi file dummy. | `documentType`, `accept`, `onSubmit`, `disabled`, `simulationOnly`. |
| `Timeline` | Menampilkan event/pesan secara kronologis. | `items`, `variant?: "case" \| "chat" \| "audit"`. |
| `ImpactCard` | Menampilkan metrik dengan numerator/denominator. | `title`, `before`, `after`, `unit`, `label`, `isSimulation`. |
| `BeforeAfterFunnel` | Membandingkan dua cohort. | `beforeStages`, `afterStages`, `afterAvailable`, `warning`. |
| `StaffDecisionModal` | Mengambil keputusan staf dengan catatan. | `caseId`, `allowedDecisions`, `onSubmit`, `requiresNote`. |
| `EmptyErrorState` | State kosong/error yang konsisten. | `type`, `title`, `description`, `actionLabel`, `onAction`. |

### 2.2 Contoh TypeScript Props

```tsx
type FunnelStage = {
  name: string;
  count: number | null;
  valueState: "available" | "unavailable";
  denominator: number | null;
  rate: number | null;
};

type FunnelChartProps = {
  stages: FunnelStage[];
  showRates?: boolean;
  onStageClick?: (stage: FunnelStage) => void;
};

type CaseRow = {
  caseId: string;
  caseRef: string;
  applicantId: string;
  firstName: string;
  status: string;
  reasonCode: string | null;
  recoveryScore: number | null;
  fraudRisk: "low" | "medium" | "high" | null;
  priority: "P0" | "P1" | "P2" | "P3" | null;
  isSimulation: boolean;
};

type ChatBubbleProps = {
  direction: "inbound" | "outbound";
  senderType: "applicant" | "agent" | "staff" | "system";
  content: string;
  sentAt: string;
  deliveryStatus?: "simulated" | "sent" | "delivered" | "failed";
  isInternal?: boolean;
};

type ImpactCardProps = {
  title: string;
  before: number | string;
  after?: number | string;
  numerator?: number;
  denominator?: number;
  label: "brief" | "seed" | "deskriptif simulasi" | "asumsi";
  isSimulation: boolean;
};
```

### 2.3 Aturan Komponen

- Komponen tidak boleh menyembunyikan label simulasi dari data yang berasal dari API.
- `RiskBadge` dengan `internal=true` tidak boleh dirender pada tampilan pendaftar.
- Detail staf merender Fraud Risk melalui `<RiskBadge level={fraudRisk} internal={true} />`; gunakan komponen ini untuk seluruh badge risiko internal.
- `ChatActionButtons` hanya menerima action dari `allowed_actions` API; jangan membuat action baru di frontend.
- `StaffDecisionModal` selalu meminta catatan untuk keputusan staf.
- `BeforeAfterFunnel` menampilkan “belum tersedia” jika cohort after belum memiliki event; jangan mengisi angka otomatis.
- Format tanggal, status, dan reason code memakai utility yang sama di seluruh halaman.

## 3. Warna & Gaya

### 3.1 Palet Dasar

| Token Tailwind | Warna contoh | Penggunaan |
|---|---|---|
| `brand-700` | `#1D4ED8` | Tombol utama, link, header aktif. |
| `brand-50` | `#EFF6FF` | Background panel informasi. |
| `slate-900` | `#0F172A` | Teks utama. |
| `slate-600` | `#475569` | Teks sekunder. |
| `slate-200` | `#E2E8F0` | Border dan divider. |
| `slate-50` | `#F8FAFC` | Background aplikasi. |
| `white` | `#FFFFFF` | Card dan chat surface. |

### 3.2 Status Recovery

| Status | Warna | Makna UI |
|---|---|---|
| `detected` | Slate | Case baru terdeteksi. |
| `agent_contacted` | Blue | Pesan agen sudah dibuat/dikirim simulasi. |
| `guided_resubmission` | Amber | Pengguna sedang diarahkan untuk unggah ulang. |
| `awaiting_resubmission` | Amber | Menunggu action pengguna. |
| `revalidation_pending` | Violet | Menunggu validasi ulang simulasi. |
| `funding_guidance` | Blue | Pengguna disetujui dan sedang diberi panduan pendanaan. |
| `first_transaction_pending` | Indigo | Menunggu transaksi pertama. |
| `human_review` | Orange | Membutuhkan staf CS/KYC. |
| `resolved` | Green | Case selesai dengan catatan. |
| `opted_out` | Gray | Pengguna berhenti menerima pesan. |

Contoh class semantic:

```js
const recoveryStatusClasses = {
  detected: "bg-slate-100 text-slate-700",
  agent_contacted: "bg-blue-100 text-blue-700",
  guided_resubmission: "bg-amber-100 text-amber-800",
  awaiting_resubmission: "bg-amber-100 text-amber-800",
  revalidation_pending: "bg-violet-100 text-violet-700",
  funding_guidance: "bg-blue-100 text-blue-700",
  first_transaction_pending: "bg-indigo-100 text-indigo-700",
  human_review: "bg-orange-100 text-orange-800",
  resolved: "bg-emerald-100 text-emerald-700",
  opted_out: "bg-slate-100 text-slate-500",
};
```

### 3.3 Fraud Risk

Fraud Risk adalah informasi internal FraudShield dan tidak ditampilkan kepada pendaftar sebagai vonis.

| Level | Warna | Makna internal |
|---|---|---|
| `low` | Green `bg-emerald-100 text-emerald-700` | Tidak ada sinyal penting pada data simulasi yang tersedia. |
| `medium` | Amber `bg-amber-100 text-amber-800` | Perlu konteks/review; jangan langsung menyimpulkan fraud. |
| `high` | Red `bg-red-100 text-red-700` | Tahan recovery otomatis dan eskalasi ke staf. |

### 3.4 Gaya Visual

- Card menggunakan `rounded-xl`, border tipis, dan shadow ringan.
- Spacing utama memakai pola `p-4`, `gap-4`, dan grid responsif.
- Tombol utama berukuran minimum 44px tinggi agar mudah disentuh.
- Warna tidak boleh menjadi satu-satunya penanda; selalu sertakan teks/status.
- Chat agent menggunakan surface biru muda, pesan pengguna menggunakan surface slate, dan pesan internal menggunakan border dashed/orange.
- Grafik funnel menggunakan bar horizontal agar count dan drop-off mudah dibaca.
- Angka simulasi memakai suffix atau caption `simulasi`, bukan hanya warna.

## 4. Skenario Demo untuk Juri

**Durasi target:** maksimal 5 menit.  
**Data:** semua skenario memakai seed dummy; tidak ada WhatsApp atau transaksi finansial nyata.

### 4.1 Ringkasan Waktu

| Bagian | Durasi |
|---|---:|
| Pembukaan dashboard dan masalah | 35 detik |
| (a) KTP buram dipulihkan | 1 menit 25 detik |
| (b) Approved belum transaksi dipandu | 45 detik |
| (c) Indikasi fraud dieskalasi | 1 menit |
| (d) Perbandingan funnel | 55 detik |
| Penutup | 20 detik |
| **Total** | **4 menit 60 detik** |

### 4.2 Langkah 0 — Pembukaan Dashboard (35 detik)

**Aksi:** Buka Dashboard Funnel sebagai admin/marketing.  
**Tampilkan:** `100 install → 42 homepage → 9 mulai KYC → 7 selesai → 5 disetujui → 3 transaksi pertama`.  
**Jelaskan:** angka berasal dari brief dan seed simulasi; dashboard menjadi tempat melihat drop-off serta kasus recovery.

**Hasil yang diharapkan:** Juri memahami masalah funnel dan melihat seluruh angka diberi label simulasi.

### 4.3 Skenario (a) — KTP Buram Dipulihkan lewat WhatsApp (1 menit 25 detik)

**Data dummy:** `CASE-006 / APP-006 / Raka`, `reason_code=KTP_BLURRY`, `Recovery Score=84` simulasi, `Fraud Risk=low` internal, `case_state=guided_resubmission`.

1. Buka Daftar Kasus Recovery dan pilih `CASE-006`.
2. Tampilkan Detail Kasus: alasan KTP buram, Recovery Score dengan label simulasi, dan FraudShield low untuk staf.
3. Klik **Buka WhatsApp Simulator**.
4. Tampilkan pesan agen dengan panduan foto ulang dan tombol **Unggah KTP dummy**.
5. Klik tombol dan kirim `dummy/APP-006/ktp-clear.jpg`.
6. Jalankan validasi ulang simulasi dengan hasil `passed`.
7. Tampilkan perubahan timeline: `kyc_resubmitted → kyc_approved → funding_guidance`.

**Hasil yang diharapkan:**

- Pengguna menerima langkah yang spesifik, tidak disalahkan, dan tidak diminta mengirim data sensitif melalui chat.
- `kyc_submissions` attempt kedua tersimpan.
- `funnel_events` mencatat `kyc_resubmitted` dan `kyc_approved`.
- Case berpindah ke panduan pendanaan; tidak ada keputusan KYC nyata.

### 4.4 Skenario (b) — Pengguna Disetujui tetapi Belum Transaksi (45 detik)

**Data dummy:** `CASE-005 / APP-005`, `reason_code=APPROVED_NO_FUNDING`, applicant status `first_transaction_pending`, recovery state `funding_guidance`.

1. Dari Dashboard, klik kartu `Approved belum funding`.
2. Buka WhatsApp Simulator untuk `CASE-005`.
3. Tampilkan pesan bahwa KYC sudah disetujui pada simulasi dan tawaran panduan pendanaan.
4. Klik **Lihat panduan** lalu **Mulai simulasi pendanaan**.
5. Tampilkan langkah berikutnya menuju transaksi pertama tanpa menjalankan transaksi finansial nyata.

**Hasil yang diharapkan:**

- Pengguna approved tidak berhenti di approval; agen melanjutkan activation journey.
- UI membedakan event/status applicant `kyc_approved`, status `first_transaction_pending`, dan recovery state `funding_guidance`; event `funding_started` dicatat bila aksi simulasi dilakukan.
- Tidak ada klaim bahwa dana atau transaksi nyata telah berhasil.

### 4.5 Skenario (c) — Indikasi Fraud Dieskalasi ke Staf (1 menit)

**Data dummy:** `CASE-008 / APP-008 / Dito`. FraudShield stub MVP mengembalikan `classification=possible_identity_fraud_indicator`, `fraud_trigger_code=IDENTITY_FIELDS_INCONSISTENT`, `fraud_risk=high`, `signals=[MANY_APPLICANTS_ONE_DEVICE, REPEATED_RESUBMISSION_FAILURE]`, dan `next_action=needs_human_review`.

1. Buka Recovery Queue dengan filter `priority=P1` dan `recovery_state=human_review`.
2. Pilih `CASE-008` dan buka Detail Kasus.
3. Tampilkan `FraudShieldPanel` untuk staf: classification `possible_identity_fraud_indicator`, sinyal, dan alasan mengapa recovery otomatis ditahan.
4. Beralih ke WhatsApp Simulator sebagai pengguna dan tampilkan pesan netral: proses perlu ditinjau staf.
5. Kembali sebagai staf, klik **Ambil alih** lalu pilih **Minta info** dengan catatan.

**Hasil yang diharapkan:**

- Recovery otomatis tidak berjalan untuk case berisiko.
- Pengguna tidak melihat label Fraud Risk atau dituduh melakukan fraud.
- Case menjadi `human_review`, `recovery_actions` dan `audit_logs` tercatat.
- Catatan internal staf tidak bocor ke chat pengguna.

### 4.6 Skenario (d) — Perbandingan Funnel Sebelum vs Sesudah (55 detik)

1. Buka Laporan Dampak.
2. Pilih cohort `simulation` dan tampilkan baseline brief/seed.
3. Tampilkan card KYC completion, recovery rate pendaftar ditolak, first-transaction rate, dan CAC per pengguna bertransaksi.
4. Jika after-cohort belum memiliki event nyata dalam seed, tampilkan `Belum tersedia`, bukan angka buatan.
5. Jika after-cohort demo telah disiapkan, tampilkan before/after dengan numerator, denominator, dan label `simulasi/asumsi`.

**Hasil yang diharapkan:**

- Juri melihat metrik yang dapat ditelusuri ke `funnel_events`.
- Perbandingan tidak disampaikan sebagai dampak produksi atau klaim penurunan CAC.
- Presenter dapat menghubungkan recovery KYC dan panduan transaksi pertama dengan funnel bisnis.

### 4.7 Penutup (20 detik)

**Aksi:** Kembali ke Dashboard Funnel.  
**Tampilkan:** tiga jalur: recovery otomatis, activation guidance, dan human review.  
**Hasil yang diharapkan:** Juri melihat alur end-to-end yang aman, terukur, dan realistis untuk prototype hackathon.

## 5. Naskah Singkat Presentasi

:::writing{variant="standard" id="31427" title="Naskah Demo SIM Recovery Agent"}
SIM Recovery Agent menjawab tantangan SIMinvest: bagaimana memulihkan pendaftar KYC yang macet atau ditolak melalui Meta Business Agent berbasis AI, lalu membawa mereka ke transaksi pertama.

Kita mulai dari funnel simulasi: 100 install, 42 sampai homepage, 9 mulai KYC, 7 selesai, 5 disetujui, dan 3 melakukan transaksi pertama. Kebocoran terbesar muncul ketika proses KYC membutuhkan perbaikan dan ketika pengguna yang sudah disetujui belum melanjutkan ke pendanaan.

Pada kasus pertama, `CASE-006` milik Raka memiliki KTP yang buram. Sistem mengklasifikasi alasan, menjalankan FraudShield, lalu menemukan bahwa kasus ini tampak seperti masalah data yang dapat diperbaiki. Agen mengirim panduan personal melalui WhatsApp Simulator. Raka mengunggah ulang file dummy, validasi simulasi berhasil, dan status bergerak ke KYC approved lalu panduan pendanaan.

Berikutnya, kita melihat `CASE-005`, pengguna yang sudah disetujui tetapi belum memulai pendanaan. Agen tidak berhenti pada approval. Agen memandu langkah pendanaan dan transaksi pertama melalui alur simulasi, tanpa menjalankan transaksi finansial nyata.

Terakhir, `CASE-008` milik Dito memiliki beberapa sinyal internal: konflik field identitas, shared device pada data simulasi, dan unggah ulang yang gagal berulang. FraudShield stub MVP mengembalikan `fraud_trigger_code=IDENTITY_FIELDS_INCONSISTENT`, `fraud_risk=high`, dan `next_action=needs_human_review`. FraudShield tidak menuduh pengguna fraud. Sistem justru menghentikan recovery otomatis dan mengeskalasi kasus ke staf CS/KYC. Pengguna menerima pesan netral, sementara staf melihat sinyal dan audit trail secara internal.

Dashboard kemudian membandingkan funnel dan hasil recovery dengan label simulasi. Nilai utama solusi ini adalah menghubungkan recovery KYC, pemeriksaan risiko, percakapan personal, human-in-the-loop, dan aktivasi transaksi pertama dalam satu alur yang dapat ditelusuri.

Semua data, skor, threshold, dan perbandingan dampak adalah simulasi. WhatsApp Business API nyata, data identitas nyata, dan keputusan KYC produksi memerlukan verifikasi serta pengembangan lanjutan.
:::

## 6. Asumsi

- Semua halaman memakai data dummy dan menampilkan `Data simulasi`.
- Nama tabel dan endpoint UI mengikuti `API_DATABASE.md`, termasuk `applicants`, `kyc_submissions`, `funnel_events`, `recovery_cases`, `whatsapp_conversations`, `whatsapp_messages`, `recovery_actions`, `consents`, `fraud_checks`, `audit_logs`, dan endpoint `/api/v1/...` yang terdokumentasi.
- React menggunakan Tailwind CSS; design system produksi dan accessibility audit lengkap berada di luar scope.
- WhatsApp Simulator adalah chat UI dengan webhook tiruan; tidak ada pesan WhatsApp nyata yang dikirim.
- `Recovery Score` 0–100, `Fraud Risk` low/medium/high, warna, priority, dan nilai after-cohort adalah simulasi/asumsi.
- Fraud Risk dan sinyal FraudShield hanya ditampilkan kepada staf sesuai role, bukan kepada pendaftar.
- UI tidak menampilkan KTP/selfie mentah, nomor identitas lengkap, nomor rekening lengkap, OTP, PIN, atau password.
- Setelah opt-out, UI menonaktifkan follow-up otomatis dan menampilkan status `opted_out`.
- Jika AI Agent gagal, UI menerima pesan fallback berbasis `template_key` dari backend.
- Jika SSE gagal, UI menggunakan refresh/polling terhadap endpoint REST.
- Perbandingan before/after hanya menampilkan after jika event cohort tersedia; UI tidak mengarang angka.
- Skenario demo menggunakan `CASE-006` (external ref `APP-006`) untuk KTP buram, `CASE-005` (external ref `APP-005`) untuk approved belum funding, dan `CASE-008` (external ref `APP-008`) untuk indikasi FraudShield.
- `StaffDecisionModal` mencatat keputusan melalui `/api/v1/recovery-cases/{case_id}/decision` dan membutuhkan catatan.
- Prototype tidak menjalankan approval KYC nyata, pendanaan nyata, transaksi nyata, atau integrasi WhatsApp Business API.

## 7. Ringkasan Perubahan

| Area | Perubahan kanonik | Hasil pada `UI_DEMO.md` |
|---|---|---|
| Sumber percakapan simulator | Percakapan diambil dari detail recovery case | WhatsApp Simulator memakai `GET /api/v1/recovery-cases/{case_id}` dan merender `conversation` serta `messages`; tidak ada endpoint percakapan terpisah. |
| Kontrak endpoint simulator dan queue | Daftar endpoint harus lengkap | WhatsApp Simulator dan Recovery Queue mencantumkan messages, resubmissions, validate, escalate, dan decision sesuai API_DATABASE. |
| Identitas kasus UI | Gunakan `case_ref` | Tabel, header detail, simulator, Recovery Queue, skenario, dan naskah demo memakai `CASE-005`, `CASE-006`, dan `CASE-008`; external ref tetap ditampilkan sebagai referensi sekunder. |
| Navigasi detail case | Response applicant memuat `case_id` dan `case_ref` | UI memakai `case_id` untuk memanggil detail recovery case dan `case_ref` untuk tampilan. |
| Komponen risiko | `RiskBadge` dengan prop `internal` | Seluruh badge risiko internal menggunakan `RiskBadge internal={true}`. |
| Filter applicant | Mengikuti kontrak `GET /api/v1/applicants` | Daftar kasus dan Recovery Queue menggunakan filter `priority`, `fraud_risk`, dan `recovery_state`. |
| Nilai AFTER | Tidak boleh memakai angka karangan | Semua nilai AFTER pada wireframe laporan menampilkan `Belum tersedia` sampai dihitung dari event hasil demo. |
| Tipe funnel | Placeholder harus type-safe | `FunnelStage.count` memakai `number | null` dan `valueState` memakai `available | unavailable`. |
| APP-005 | Applicant status dan recovery state harus dibedakan | Skenario `CASE-005` menampilkan applicant status `first_transaction_pending` dan recovery state `funding_guidance`. |
| Skenario FraudShield MVP | Stub berbasis seed/rule untuk APP-008 | Skenario `CASE-008` menampilkan `IDENTITY_FIELDS_INCONSISTENT` sebagai `fraud_trigger_code`, `fraud_risk=high`, `next_action=needs_human_review`, lalu state `human_review`. |

