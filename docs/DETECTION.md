# Detection & Recovery Design

## SIM Recovery Agent dengan Modul FraudShield

**Use case:** Pemulihan KYC dan aktivasi transaksi pertama  
**Perusahaan:** SIMinvest, aplikasi investasi ritel digital milik Sinar Mas Sekuritas  
**Status:** Prototype hackathon  
**Kanal demo:** WhatsApp Simulator berbasis web  
**Data:** Seluruh data, skor, bobot, threshold, dan hasil model pada dokumen ini adalah data dummy atau simulasi/asumsi.

> AI Agent pada prototype ini adalah simulasi konsep Meta Business Agent; integrasi WhatsApp Business API nyata berada di luar cakupan.

Dokumen ini menjelaskan bagaimana SIM Recovery Agent mendeteksi pendaftar yang macet/ditolak, mengklasifikasi alasan, menjalankan FraudShield, menentukan jalur recovery atau eskalasi, dan membantu pengguna menuju transaksi pertama. Dokumen ini melengkapi [PRD.md](PRD.md) dan [ARCHITECTURE.md](ARCHITECTURE.md).

### Glossary Status Kanonik

| Istilah | Makna kanonik |
|---|---|
| `kyc_approved` | Funnel event/status applicant, bukan state recovery. |
| `funding_guidance` | State recovery setelah applicant menerima event/status `kyc_approved`. |
| `needs_more_information` | Classification internal ketika data belum cukup; bukan state recovery dan bukan `next_action`. |
| `needs_human_review` | Nilai kanonik `next_action` dari classifier atau FraudShield untuk routing ke staf. |
| `human_review` | Hanya nilai `recovery_cases.state` setelah case diarahkan ke Recovery Queue/staf. |
| `fraud_trigger_code` | Kode sinyal FraudShield seperti `IDENTITY_FIELDS_INCONSISTENT`; bukan `reason_code` recovery. |
| Eskalasi | `recovery_cases.state='human_review'` + `recovery_actions` + `audit_logs`; halaman staf disebut Recovery Queue. |

## 1. Klasifikasi Alasan Gagal/Macet KYC

Classifier menghasilkan `reason_code`, deskripsi, sumber sinyal, dan `next_action`. Jika data tidak cukup, classifier menggunakan `classification=needs_more_information` dan `next_action=needs_human_review`; nilai `human_review` baru digunakan pada `recovery_cases.state` setelah case diarahkan ke Recovery Queue.

### 1.1 Tabel Klasifikasi

| Kode alasan | Deskripsi | Cara mendeteksi pada prototype | Tindakan pemulihan | Template pesan simulasi |
|---|---|---|---|---|
| `KTP_BLURRY` | Foto KTP tidak cukup jelas untuk dibaca pada hasil KYC simulasi. | `kyc_submissions.reason_code`, flag kualitas gambar simulasi, atau input seed `document_quality=blurry`. | Minta unggah ulang KTP dengan pencahayaan cukup, seluruh sudut terlihat, dan tanpa pantulan berlebih. | “Hai {{first_name}}, foto KTP kamu terlihat kurang jelas. Yuk unggah ulang foto KTP yang tidak blur dan seluruh bagiannya terlihat. Jika butuh bantuan, pilih **Bantuan staf**.” |
| `SELFIE_BLURRY` | Foto selfie tidak cukup jelas atau wajah tidak terlihat baik pada hasil KYC simulasi. | Flag kualitas selfie simulasi atau `kyc_submissions.reason_code=SELFIE_BLURRY`. | Minta ambil selfie ulang dengan wajah terlihat jelas dan mengikuti instruksi pada layar. | “Hai {{first_name}}, selfie kamu belum cukup jelas untuk diproses. Silakan ambil selfie ulang di tempat terang dan pastikan wajah terlihat penuh.” |
| `NPWP_MISMATCH` | Informasi NPWP tidak cocok dengan data yang tersedia pada hasil KYC simulasi. | Perbandingan `npwp_name` dan nama pendaftar pada seed data; jangan menampilkan nomor lengkap di chat. | Minta periksa kembali data yang diketik atau eskalasi jika pengguna yakin datanya benar. | “Data NPWP kamu belum cocok dengan data pendaftaran. Periksa kembali penulisan data, lalu kirim ulang melalui halaman resmi SIMinvest. Jangan kirim nomor lengkap di chat.” |
| `BANK_INFO_MISMATCH` | Informasi bank tidak cocok dengan data pendaftaran pada skenario simulasi. | Perbandingan field bank simulasi, status validasi, dan `kyc_submissions.reason_code`. | Minta periksa nama pemilik rekening dan data bank melalui form resmi; eskalasi jika tetap tidak cocok. | “Informasi bank kamu belum cocok dengan data pendaftaran. Silakan periksa kembali melalui halaman resmi SIMinvest. Untuk keamanan, jangan kirim PIN atau password lewat chat.” |
| `KYC_STUCK` | Pendaftar memulai KYC tetapi tidak melakukan event lanjutan dalam ambang waktu simulasi. | Tidak ada `kyc_step_completed` setelah `stuck_after_minutes` simulasi pada tahap tertentu. | Kirim pengingat satu kali, tampilkan langkah terakhir, dan tawarkan bantuan staf. | “Hai {{first_name}}, proses KYC kamu belum selesai di langkah {{last_step}}. Kamu bisa melanjutkan dari langkah tersebut atau memilih **Bantuan staf**.” |
| `APPROVED_NO_FUNDING` | KYC sudah disetujui tetapi pengguna belum memulai pendanaan dalam periode simulasi. | Ada event `kyc_approved`, tidak ada `funding_started` setelah ambang simulasi. | Berikan panduan pendanaan, jawab pertanyaan dasar, dan tawarkan bantuan manusia. | “Selamat, KYC kamu sudah disetujui. Kalau siap, kami bisa memandu langkah pendanaan pertama melalui alur resmi SIMinvest.” |
| `FUNDED_NO_FIRST_TRANSACTION` | Pengguna sudah mendanai tetapi belum menyelesaikan transaksi pertama dalam periode simulasi. | Ada event `funding_completed`, tidak ada `first_transaction_completed` setelah ambang simulasi. | Berikan panduan transaksi pertama dan tautan simulasi; jangan mengklaim transaksi telah berhasil. | “Dana kamu sudah tercatat pada skenario ini. Mau melihat panduan untuk melakukan transaksi pertama? Kamu juga bisa meminta bantuan staf.” |

### 1.2 Prioritas Klasifikasi

Jika beberapa alasan muncul bersamaan, classifier menggunakan urutan berikut sebagai aturan prototype:

1. `possible_identity_fraud_indicator` dari FraudShield → jangan mulai recovery otomatis; masuk review staf.
2. `KTP_BLURRY`, `SELFIE_BLURRY`, `NPWP_MISMATCH`, atau `BANK_INFO_MISMATCH` → recovery terarah setelah FraudShield menyatakan risiko rendah.
3. `KYC_STUCK` → pengingat berdasarkan langkah terakhir yang diketahui.
4. `APPROVED_NO_FUNDING` → panduan pendanaan.
5. `FUNDED_NO_FIRST_TRANSACTION` → panduan transaksi pertama.
6. Data tidak cukup atau konflik antar-event → `next_action=needs_human_review`; setelah dieskalasi, `recovery_cases.state` menjadi `human_review`.

Aturan urutan tersebut adalah desain simulasi. Ia bukan kebijakan KYC atau standar industri.

### 1.3 Kontrak Output Classifier

```json
{
  "applicant_id": "APP-001",
  "reason_code": "KTP_BLURRY",
  "reason_label": "Foto KTP kurang jelas",
    "source": "simulated_kyc_submission",
  "last_known_step": "document_upload",
  "recommended_action": "guided_resubmission",
  "is_simulation": true
}
```

## 2. Aturan Pemicu Pemulihan

### 2.1 Definisi “Macet”

Pendaftar disebut **macet** jika event terakhir menunjukkan proses belum selesai dan tidak ada event kemajuan setelah ambang waktu pada tahap tersebut. Ambang berikut adalah **contoh simulasi**, bukan SLA atau standar industri.

| Tahap | Event awal | Contoh ambang simulasi | Kondisi macet |
|---|---|---:|---|
| Setelah membuka KYC | `kyc_started` | 24 jam | Tidak ada `kyc_step_completed` atau `kyc_submitted`. |
| Setelah mengisi data dasar | `kyc_data_started` | 12 jam | Tidak ada event lanjut ke unggah dokumen. |
| Setelah diminta unggah dokumen | `document_upload_started` | 6 jam | Tidak ada `document_uploaded` atau `kyc_submitted`. |
| Setelah ditolak | `kyc_rejected` | 24 jam | Tidak ada `recovery_started` atau `kyc_resubmitted`. |
| Setelah KYC disetujui | `kyc_approved` | 72 jam | Tidak ada `funding_started`. |
| Setelah pendanaan | `funding_completed` | 72 jam | Tidak ada `first_transaction_completed`. |

Waktu dan event harus dibaca dari `funnel_events`, bukan dari waktu pengiriman pesan. Jika timestamp hilang atau sumber event tidak dikenal, sistem tidak boleh menandai pengguna otomatis sebagai macet.

### 2.2 Pemicu Recovery

```text
if status == kyc_rejected:
    classify_reason()
    run_fraudshield()
    if Fraud Risk == low and reason is correctable:
        create_recovery_case()

if no_progress_after_simulated_threshold:
    classify_reason(KYC_STUCK / APPROVED_NO_FUNDING / FUNDED_NO_FIRST_TRANSACTION)
    run_fraudshield_if_identity_data_is_involved()
    create_recovery_case()
```

Recovery tidak dipicu jika:

- pengguna telah memilih opt-out;
- kasus sudah berada di antrean staf dan belum diselesaikan;
- tidak ada consent simulasi untuk pesan;
- ada indikasi duplicate event yang belum di-idempotensi; atau
- data terlalu tidak lengkap untuk menentukan langkah yang aman.

### 2.3 Prioritas Kasus

Prioritas berikut adalah **simulasi/asumsi** untuk mengurutkan `Recovery Queue`, bukan severity resmi.

| Prioritas simulasi | Kondisi | Respons |
|---|---|---|
| `P0` | Indikasi FraudShield berlapis, konflik identitas berat, atau unggah ulang gagal berulang disertai sinyal lain. | Hentikan recovery otomatis dan tempatkan di Recovery Queue dengan `state=human_review`. |
| `P1` | Indikasi FraudShield tunggal yang perlu konfirmasi, data antar-event tidak konsisten, atau pengguna meminta staf. | Tahan pesan otomatis berikutnya; arahkan `next_action=needs_human_review`. |
| `P2` | Masalah data yang tampak dapat diperbaiki, misalnya KTP/selfie buram, tanpa sinyal risiko tambahan. | Recovery otomatis dengan panduan dan satu alur resubmission. |
| `P3` | Pengguna approved belum mendanai atau sudah mendanai tetapi belum transaksi pertama. | Panduan aktivasi dengan batas frekuensi simulasi. |

## 3. Modul FraudShield

FraudShield adalah modul pemeriksaan risiko sebelum agen memberi panduan recovery. Modul ini membedakan kesalahan data yang tampak dapat diperbaiki dari indikasi yang perlu ditinjau. Semua rule di bawah adalah **contoh simulasi** dan bukan standar industri, threshold resmi, atau bukti fraud.

### 3.1 Keluaran FraudShield

| Keluaran | Arti pada prototype | Dampak alur |
|---|---|---|
| `correctable_data_issue` | Sinyal yang tersedia lebih konsisten dengan kesalahan kualitas/ketidakcocokan data biasa. | Recovery terarah dapat dimulai setelah validasi dasar. |
| `possible_identity_fraud_indicator` | Terdapat kombinasi sinyal yang perlu ditinjau manusia. | Hentikan recovery otomatis dan set `next_action=needs_human_review`; state case menjadi `human_review`. Jangan mengungkap label ini kepada pengguna. |
| `needs_more_information` | Classification internal ketika data tidak cukup atau konflik belum dapat disimpulkan. | Set `next_action=needs_human_review`; jika case diarahkan ke staf, ubah `recovery_cases.state` menjadi `human_review`. |
| `next_action=needs_human_review` | Hasil routing internal ketika classifier/FraudShield tidak aman untuk recovery otomatis. | Orchestrator mengarahkan case ke `recovery_cases.state=human_review` bila eskalasi dibuat. |

### 3.2 Rule Simulasi

| Kode rule | Sinyal simulasi | Interpretasi hati-hati | Tindakan awal |
|---|---|---|---|
| `IDENTITY_FIELDS_INCONSISTENT` | Nama/tanggal lahir pada dua unggahan simulasi berbeda tanpa penjelasan. | Bisa merupakan kesalahan input, perubahan data, atau indikasi lain; tidak membuktikan pemalsuan. | Tandai untuk review jika tidak dapat dijelaskan; jangan memberi instruksi sensitif lewat chat. |
| `MANY_APPLICANTS_ONE_DEVICE` | Satu `device_id` simulasi terkait dengan beberapa pendaftar dalam jangka waktu contoh. | Bisa berupa perangkat keluarga/shared device; perlu konteks. | Naikkan sinyal dan minta review jika digabung dengan sinyal lain. |
| `REPEATED_RESUBMISSION_FAILURE` | Unggah ulang gagal berulang dengan alasan identitas/data, bukan hanya kualitas gambar. | Bisa karena masalah teknis atau data yang salah; bukan bukti fraud. | Batasi recovery otomatis dan tawarkan staf. |
| `DOCUMENT_FIELDS_CHANGE_REPEATEDLY` | Field identitas berubah pada beberapa resubmission simulasi. | Bisa karena salah ketik; perlu melihat pola dan konteks. | Tambahkan sinyal untuk review, jangan langsung menolak. |
| `KYC_RESULT_CONFLICT` | Hasil KYC provider simulasi bertentangan dengan data internal seed. | Bisa merupakan data seed yang tidak sinkron. | Tahan aksi otomatis dan set `next_action=needs_human_review`. |
| `UNUSUAL_RECOVERY_PATTERN` | Beberapa case dibuka/diubah dalam pola yang tidak lazim pada dataset simulasi. | Hanya sinyal anomali; tidak menunjukkan siapa yang melakukan fraud. | Kirim ke review jika dikombinasikan dengan sinyal identitas. |

### 3.3 Prinsip Rule

- Satu rule tidak cukup untuk menyatakan identitas palsu.
- Sinyal harus disertai kode, sumber data, timestamp, dan `rule_version`.
- Field kosong tidak boleh otomatis dianggap mismatch atau anomali.
- Shared device, perubahan data, dan gagal unggah dapat memiliki alasan sah.
- FraudShield tidak menampilkan label internal `possible_identity_fraud_indicator` kepada pengguna.
- Staf melihat sinyal dan bukti yang tersedia, bukan kesimpulan absolut.
- Jika rule engine gagal, classification aman adalah `needs_more_information` dengan `next_action=needs_human_review`; jika eskalasi dibuat, catat `recovery_cases.state='human_review'`, `recovery_actions`, dan `audit_logs`. Ini bukan pemulihan penuh dan bukan penolakan otomatis.

### 3.4 Pseudocode FraudShield

```text
function assess_fraudshield(applicant, kyc_submission, history):
    signals = []

    if identity_fields_conflict(kyc_submission, history):
        signals.append("IDENTITY_FIELDS_INCONSISTENT")
    if same_device_has_many_applicants(applicant.device_id, history):
        signals.append("MANY_APPLICANTS_ONE_DEVICE")
    if repeated_failures(applicant, history):
        signals.append("REPEATED_RESUBMISSION_FAILURE")
    if document_fields_change_repeatedly(history):
        signals.append("DOCUMENT_FIELDS_CHANGE_REPEATEDLY")

    if data_is_insufficient(applicant, kyc_submission, history):
        classification = "needs_more_information"
        next_action = "needs_human_review"
    elif has_multiple_identity_signals(signals):
        classification = "possible_identity_fraud_indicator"
        next_action = "needs_human_review"
    elif only_quality_or_simple_mismatch(kyc_submission, signals):
        classification = "correctable_data_issue"
        next_action = "automatic_recovery"
    else:
        classification = "needs_more_information"
        next_action = "needs_human_review"

    fraud_risk = classify_fraud_risk(signals)  # low/medium/high, simulasi

    return {
        "classification": classification,
        "fraud_trigger_code": signals[0] if signals else None,
        "fraud_risk": fraud_risk,
        "signals": signals,
        "next_action": next_action,
        "is_simulation": true
    }
```

### 3.5 FraudShield Stub untuk MVP

MVP menggunakan **FraudShield stub** berbasis seed dan rule sederhana agar kasus APP-008 dapat didemokan tanpa model fraud produksi. Stub wajib mengembalikan `classification`, `fraud_trigger_code`, `fraud_risk` (`low`/`medium`/`high`), `signals`, dan `next_action`.

Routing minimum untuk demo:

- APP-006: `correctable_data_issue`, `fraud_trigger_code=null`, `fraud_risk=low`, dan recovery otomatis untuk `KTP_BLURRY`.
- APP-008: `possible_identity_fraud_indicator`, `fraud_trigger_code=IDENTITY_FIELDS_INCONSISTENT`, `fraud_risk=high`, `next_action=needs_human_review`, lalu `recovery_cases.state=human_review` setelah eskalasi.

Stub ini hanya untuk routing demo dan bukan pengganti FraudShield lengkap. Rule tambahan, model anomali, evaluasi, dan hardening berada di luar MVP dan dapat dikerjakan setelah alur recovery end-to-end stabil.

## 4. Pendekatan Machine Learning

Machine learning pada prototype hanya berfungsi sebagai sinyal tambahan. Ia tidak menggantikan classifier rule-based, FraudShield, staf CS/KYC, atau keputusan KYC produksi.

### 4.1 Model yang Realistis untuk Hackathon

#### Isolation Forest untuk Anomali Recovery

Isolation Forest dapat dipakai untuk menandai pola recovery yang berbeda dari mayoritas data dummy, misalnya banyak pendaftar pada satu device simulasi atau percobaan resubmission yang tidak biasa. Model menghasilkan `anomaly_score`, bukan keputusan fraud.

#### Logistic Regression untuk Peluang Pulih

Logistic Regression dapat digunakan secara opsional untuk menghasilkan peluang pulih dari data simulasi, misalnya apakah pengguna dengan alasan KTP buram menyelesaikan resubmission setelah menerima panduan. Output ini menjadi input `Recovery Score`, bukan jaminan pengguna akan pulih.

Jika waktu terbatas, gunakan satu model Isolation Forest atau mock adapter deterministik. Sistem harus menyimpan `model_name`, `model_version`, `feature_version`, dan `is_simulation=true`.

### 4.2 Fitur Model

| Fitur | Tipe | Contoh simulasi | Model/tujuan |
|---|---|---|---|
| `hours_since_last_progress` | Numerik | 8.5 | Deteksi macet dan peluang recovery. |
| `kyc_step_index` | Numerik | 2 | Konteks tahap pengguna. |
| `reason_code_encoded` | Kategorikal | `KTP_BLURRY` | Peluang recovery berdasarkan alasan simulasi. |
| `resubmission_count` | Numerik | 1 | Risiko loop gagal dan peluang pulih. |
| `prior_message_response` | Biner | 0/1 | Sinyal engagement simulasi. |
| `device_applicant_count` | Numerik | 2 | Sinyal FraudShield anomali; bukan bukti fraud. |
| `identity_field_conflict_count` | Numerik | 0/1/2 | Sinyal konsistensi identitas. |
| `funding_started` | Biner | 0/1 | Tahap activation. |
| `days_since_approval` | Numerik | 3 | Pemicu panduan pendanaan. |
| `days_since_funding` | Numerik | 2 | Pemicu panduan transaksi pertama. |

Jangan memasukkan `applicant_id`, nomor KTP, nomor rekening, atau identifier mentah sebagai fitur. Identifier dapat membuat model menghafal data, bukan belajar pola.

### 4.3 Cara Membuat Data Dummy

1. Buat pendaftar dummy dengan beberapa alasan KYC yang tercantum pada PRD.
2. Buat event normal dan event macet dengan timestamp relatif yang dapat diulang.
3. Buat contoh recovery berhasil setelah satu pesan dan satu resubmission.
4. Buat contoh recovery gagal atau eskalasi untuk menguji batas alur.
5. Buat beberapa pola FraudShield simulasi, seperti konflik field, shared device, dan gagal unggah berulang.
6. Pisahkan seed demo dari data training simulasi agar contoh demo tidak dinilai sebagai data yang sama.
7. Gunakan random seed tetap dan simpan label `simulation` pada setiap row.
8. Jangan mengartikan proporsi dummy sebagai proporsi nasabah atau tingkat fraud nyata.

Contoh data tabular:

```text
hours_since_progress,step_index,reason_code,resubmission_count,device_applicant_count,identity_conflict,recovered
2.0,2,KTP_BLURRY,0,1,0,1
30.0,2,KTP_BLURRY,1,1,0,1
48.0,2,NPWP_MISMATCH,2,2,1,0
5.0,1,KYC_STUCK,0,1,0,1
80.0,1,KYC_STUCK,0,4,1,0
```

Baris dan label di atas adalah contoh simulasi.

### 4.4 Contoh Kode Python Singkat

Kode berikut menggabungkan dua contoh sederhana: Isolation Forest untuk anomali dan Logistic Regression untuk peluang pulih. Kode bersifat ilustratif; preprocessing, evaluasi, dan versioning harus disiapkan sebelum penggunaan yang lebih serius.

```python
from __future__ import annotations

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

# Semua baris adalah data simulasi.
# [hours_since_progress, step_index, resubmission_count,
#  device_applicant_count, identity_conflict, prior_response]
X = np.array([
    [2.0, 2, 0, 1, 0, 1],
    [30.0, 2, 1, 1, 0, 1],
    [48.0, 2, 2, 2, 1, 0],
    [5.0, 1, 0, 1, 0, 1],
    [80.0, 1, 0, 4, 1, 0],
    [12.0, 2, 1, 1, 0, 1],
])

# Label pulih simulasi: 1 = pulih, 0 = belum pulih.
y_recovery = np.array([1, 1, 0, 1, 0, 1])

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

anomaly_model = IsolationForest(
    n_estimators=50,       # konfigurasi simulasi
    contamination=0.20,    # proporsi anomali simulasi
    random_state=42,
)
anomaly_model.fit(X_scaled)

recovery_model = LogisticRegression(random_state=42)
recovery_model.fit(X_scaled, y_recovery)

new_case = np.array([[24.0, 2, 1, 1, 0, 1]])
new_case_scaled = scaler.transform(new_case)

is_anomaly = anomaly_model.predict(new_case_scaled)[0] == -1
recovery_probability = recovery_model.predict_proba(new_case_scaled)[0, 1]

print({
    "is_anomaly": bool(is_anomaly),
    "recovery_probability_simulation": round(float(recovery_probability), 3),
    "is_simulation": True,
})
```

Catatan:

- `contamination`, ukuran model, label, dan probabilitas pada output adalah simulasi.
- `recovery_probability_simulation` bukan probabilitas produksi dan bukan jaminan pemulihan.
- Dengan dataset kecil, jangan menggunakan metrik model sebagai klaim performa.
- Jika model tidak tersedia, rule-based classifier dan template fallback tetap harus bekerja.

## 5. Skor dan Keputusan

### 5.1 Recovery Score 0–100

`Recovery Score` adalah skor simulasi yang menggambarkan seberapa cocok sebuah kasus untuk diarahkan ke recovery otomatis. Skor ini bukan probabilitas statistik dan bukan jaminan pendaftar akan pulih.

Contoh formula simulasi:

```text
recovery_score =
    40% × base_reason_recoverability
  + 25% × user_engagement_signal
  + 20% × data_completeness_signal
  + 15% × model_recovery_probability
```

Bobot, normalisasi, dan rentang 0–100 di atas adalah **simulasi/asumsi**. Sinyal FraudShield tidak digunakan untuk menaikkan Recovery Score; sinyal risiko justru membatasi atau menghentikan recovery otomatis.

Contoh interpretasi simulasi:

| Recovery Score simulasi | Arti untuk routing |
|---:|---|
| 70–100 | Cocok untuk recovery otomatis jika Fraud Risk rendah. |
| 40–69 | Perlu langkah recovery yang lebih hati-hati atau review staf tergantung Fraud Risk. |
| 0–39 | Jangan mendorong recovery otomatis; minta informasi tambahan atau review staf. |

### 5.2 Fraud Risk low/medium/high

`Fraud Risk` adalah kategori sinyal internal FraudShield. Ia tidak boleh disampaikan kepada pengguna sebagai vonis.

| Fraud Risk | Arti pada prototype | Contoh routing |
|---|---|---|
| `low` | Tidak ada sinyal risiko penting pada data simulasi yang tersedia. | Recovery otomatis dapat dipertimbangkan untuk masalah data yang jelas. |
| `medium` | Ada satu sinyal yang membutuhkan konteks atau beberapa sinyal ringan. | Review staf atau recovery terbatas dengan guardrail. |
| `high` | Ada kombinasi sinyal yang memerlukan pemeriksaan manusia. | Tahan recovery otomatis dan eskalasi ke staf. |

Kategori dan rule penentu di atas adalah contoh simulasi, bukan standar industri.

### 5.3 Matriks Keputusan Simulasi

| Fraud Risk | Recovery Score | Keputusan prototype | Aksi |
|---|---:|---|---|
| low | 70–100 | Pemulihan otomatis | Kirim template/AI message, izinkan satu alur resubmission, lalu validasi ulang. |
| low | 0–69 | Recovery terbatas | Minta klarifikasi atau satu langkah perbaikan; jika tidak jelas, review staf. |
| medium | 70–100 | Review staf terarah | Tahan pesan otomatis lanjutan, masukkan ke queue, staf dapat mengizinkan recovery. |
| medium | 0–69 | Review staf | Jangan menyimpulkan fraud; minta staf menilai konteks. |
| high | Semua skor | Tahan dan eskalasi | Hentikan recovery otomatis; simpan sinyal internal dan kirim pesan netral. |

Nama keputusan `pemulihan otomatis`, `review staf`, dan `tahan` adalah routing prototype. Ia bukan keputusan final KYC atau keputusan hukum.

### 5.4 Pseudocode Skor dan Routing

```text
function decide_recovery(case):
    reason = classify_kyc_reason(case)
    fraud = assess_fraudshield(case)
    recovery_score = calculate_recovery_score(case, reason)

    if case.opted_out:
        return decision("no_contact", reason, fraud, recovery_score)

    if fraud.next_action == "needs_human_review":
        return decision("hold_and_escalate", reason, fraud, recovery_score)

    if fraud.fraud_risk == "low" and recovery_score >= 70:
        return decision("automatic_recovery", reason, fraud, recovery_score)

    return decision("hold_and_escalate", reason, fraud, recovery_score)
```

### 5.5 Contoh Hitungan Simulasi

Kasus contoh: KTP buram, pengguna merespons pesan, tidak ada konflik identitas, dan model menghasilkan peluang pulih simulasi `0,80`.

```text
base_reason_recoverability = 85
user_engagement_signal     = 80
data_completeness_signal   = 90
model_recovery_probability = 80

Recovery Score
= (0,40 × 85) + (0,25 × 80) + (0,20 × 90) + (0,15 × 80)
= 34 + 20 + 18 + 12
= 84  # simulasi

Fraud Risk = low  # hasil rule simulasi
Keputusan  = automatic_recovery
```

Contoh output terstruktur:

```json
{
  "reason_code": "KTP_BLURRY",
  "fraud_risk": "low",
  "recovery_score": 84,
  "decision": "automatic_recovery",
  "next_action": "send_guided_resubmission",
  "is_simulation": true
}
```

Angka `85`, `80`, `90`, `84`, dan kategori pada contoh ini adalah simulasi/asumsi.

## 6. Peran AI Agent

### 6.1 Tanggung Jawab

AI Agent menerima context terstruktur dari `Recovery Orchestrator` dan menghasilkan pesan/action yang berada dalam daftar yang diizinkan. AI Agent tidak menjalankan routing sendiri dan tidak menulis status langsung ke database.

AI Agent dapat:

- menjelaskan alasan recovery dalam bahasa yang mudah dipahami;
- memberi langkah perbaikan yang relevan dengan `reason_code`;
- memandu pengguna yang approved menuju pendanaan dan transaksi pertama;
- menawarkan bantuan staf dan opt-out; dan
- menggunakan template fallback ketika provider AI tidak tersedia.

AI Agent tidak boleh:

- menjanjikan approval KYC, pendanaan berhasil, atau transaksi berhasil;
- mengungkap kepada pengguna bahwa mereka memiliki `Fraud Risk medium/high` atau label internal fraud;
- menyatakan pengguna melakukan pemalsuan atau fraud;
- meminta OTP, PIN, password, secret, atau kode keamanan;
- meminta KTP/selfie/nomor rekening lengkap dikirim melalui chat jika alur resmi tersedia;
- mengubah `Recovery Score`, `Fraud Risk`, status KYC, atau keputusan staf;
- menghubungi pengguna setelah opt-out; atau
- mengirim pesan melampaui batas frekuensi simulasi.

### 6.2 Context Minimum

```json
{
  "applicant_first_name": "Bima",
  "reason_code": "KTP_BLURRY",
  "last_known_step": "document_upload",
  "allowed_actions": ["resubmit_document", "request_human", "opt_out"],
  "fraud_risk_for_routing_only": "low",
  "conversation_language": "id-ID",
  "is_simulation": true
}
```

`fraud_risk_for_routing_only` hanya boleh dipakai oleh orchestrator untuk memilih jalur. Nilai tersebut tidak boleh muncul pada pesan pengguna.

### 6.3 System Prompt

```text
Anda adalah SIM Recovery Agent untuk prototype SIMinvest.

Tugas:
1. Bantu pendaftar memahami langkah pemulihan KYC atau langkah menuju transaksi pertama.
2. Gunakan hanya reason_code, last_known_step, allowed_actions, dan fakta yang diberikan.
3. Gunakan Bahasa Indonesia yang singkat, ramah, netral, dan tidak menghakimi.
4. Jelaskan masalah sebagai "data perlu diperbaiki" atau "proses perlu ditinjau".
5. Jangan pernah menjanjikan persetujuan KYC, pendanaan berhasil, atau transaksi berhasil.
6. Jangan mengungkap Fraud Risk, sinyal FraudShield, atau dugaan pemalsuan kepada pengguna.
7. Jangan meminta OTP, PIN, password, secret, atau kode keamanan.
8. Jangan meminta KTP/selfie/data rekening lengkap melalui chat; arahkan ke halaman resmi yang tersedia.
9. Hormati opt-out. Jika pengguna memilih berhenti, balas konfirmasi singkat dan jangan menawarkan follow-up otomatis.
10. Hanya tawarkan aksi yang ada dalam allowed_actions.
11. Jika pengguna meminta manusia, pilih action request_human.
12. Jika context tidak cukup, katakan bahwa kasus akan dibantu staf dan jangan menebak.
13. Jika is_simulation=true, gunakan disclaimer singkat bahwa ini adalah simulasi.

Output JSON saja:
{
  "message": "...",
  "action": "resubmit_document | funding_guidance | first_transaction_guidance | request_human | opt_out | none",
  "needs_human": true,
  "is_simulation": true
}
```

### 6.4 Guardrail Frekuensi Pesan

Batas berikut adalah **contoh simulasi** untuk mencegah spam pada demo:

- maksimal satu pesan recovery awal per case;
- maksimal satu pengingat setelah pengguna tidak merespons dalam jangka waktu simulasi;
- maksimal tiga pesan otomatis untuk satu case sebelum review staf;
- hentikan pesan otomatis setelah opt-out, request human, atau status `resolved`; dan
- jangan mengirim ulang pesan yang sama jika event idempotency key sudah tercatat.

Batas ini bukan kebijakan WhatsApp atau kebijakan produksi dan harus diverifikasi sebelum integrasi nyata.

### 6.5 Fallback Jika AI Tidak Tersedia

Fallback menggunakan `reason_code` dan template terkontrol. Ia tidak perlu membuat teks baru dan tidak boleh mengubah keputusan routing.

```python
FALLBACK_TEMPLATES = {
    "KTP_BLURRY": (
        "Foto KTP kamu belum cukup jelas. Silakan unggah ulang melalui "
        "halaman resmi SIMinvest. Pilih Bantuan staf jika masih mengalami kendala."
    ),
    "SELFIE_BLURRY": (
        "Selfie kamu belum cukup jelas. Silakan ambil ulang di tempat terang "
        "melalui halaman resmi SIMinvest."
    ),
    "KYC_STUCK": (
        "Proses KYC kamu belum selesai. Kamu dapat melanjutkan dari langkah "
        "terakhir atau meminta Bantuan staf."
    ),
    "APPROVED_NO_FUNDING": (
        "KYC kamu sudah disetujui pada simulasi ini. Kami dapat memandu "
        "langkah pendanaan melalui alur resmi SIMinvest."
    ),
    "FUNDED_NO_FIRST_TRANSACTION": (
        "Kami dapat memandu langkah transaksi pertama melalui alur resmi "
        "SIMinvest. Jika perlu, pilih Bantuan staf."
    ),
}
```

## 7. Contoh Percakapan WhatsApp

Semua percakapan berikut adalah contoh untuk WhatsApp Simulator. Nama dan status bukan data pengguna nyata.

### 7.1 Skenario A — KTP Buram Dipulihkan

**Konteks internal simulasi:** `reason_code=KTP_BLURRY`, `Fraud Risk=low`, `Recovery Score=84`, keputusan `automatic_recovery`. Nilai skor tidak ditampilkan kepada pengguna.

```text
Agen: Hai Bima, proses KYC kamu belum selesai karena foto KTP yang dikirim
      terlihat kurang jelas.

Agen: Silakan unggah ulang foto KTP melalui halaman resmi SIMinvest.
      Pastikan seluruh bagian KTP terlihat, pencahayaan cukup, dan tidak blur.

      [Unggah ulang] [Bantuan staf] [Berhenti menerima pesan]

Bima: Unggah ulang

Agen: Silakan lanjutkan unggahan melalui halaman resmi SIMinvest. Jangan kirim
      nomor identitas lengkap melalui chat ini.

Bima: [Mengirim file dummy KTP yang lebih jelas]

Agen: Terima kasih. Data kamu sedang divalidasi ulang pada simulasi ini.
      Kami akan menampilkan langkah berikutnya setelah hasil validasi tersedia.

Sistem: event kyc_resubmitted → validasi simulasi lulus → kyc_approved

Agen: KYC kamu telah disetujui pada simulasi ini. Selanjutnya, kamu dapat
      melihat panduan pendanaan melalui alur resmi SIMinvest.
```

### 7.2 Skenario B — Sudah Disetujui tetapi Belum Transaksi

**Konteks simulasi:** `reason_code=APPROVED_NO_FUNDING`, belum ada event `funding_started`. Tidak ada keputusan finansial yang dijalankan.

```text
Agen: Hai Sari, KYC kamu sudah disetujui pada simulasi ini.

Agen: Apakah kamu ingin melihat panduan langkah pendanaan pertama?

      [Lihat panduan] [Tanya staf] [Berhenti menerima pesan]

Sari: Lihat panduan

Agen: Langkah berikutnya adalah membuka halaman pendanaan resmi SIMinvest,
      memilih metode yang tersedia, lalu mengikuti instruksi di halaman tersebut.
      Prototype ini tidak menjalankan pendanaan nyata.

Agen: Jika kamu sudah siap, pilih tombol simulasi berikutnya.

      [Mulai simulasi pendanaan] [Tanya staf]

Sari: Saya masih ragu.

Agen: Tidak masalah. Saya dapat menghubungkan kamu ke staf untuk menjawab
      pertanyaan tentang langkahnya.

      [Minta bantuan staf] [Berhenti menerima pesan]
```

### 7.3 Skenario C — Indikasi Fraud Dieskalasi

**Konteks internal simulasi:** terdapat konflik field identitas, shared device, dan gagal unggah berulang. Pengguna tidak melihat label `Fraud Risk`.

```text
Agen: Hai Dito, kami perlu meninjau kembali data KYC kamu sebelum proses
      dapat dilanjutkan.

Agen: Untuk keamanan, proses pemulihan otomatis dihentikan sementara.
      Seorang staf akan membantu meninjau langkah berikutnya.

      [Tunggu bantuan staf] [Berhenti menerima pesan]

Dito: Kenapa dihentikan? Apakah saya dianggap fraud?

Agen: Saya tidak dapat menyimpulkan atau menjelaskan keputusan pemeriksaan
      melalui chat. Kasus kamu sedang diarahkan ke staf untuk ditinjau.
      Jangan kirim OTP, PIN, password, atau kode keamanan melalui chat.

Staf CS/KYC: Halo Dito, saya akan membantu meninjau kasus ini. Kami akan
             memberikan langkah berikutnya melalui alur resmi SIMinvest.

Sistem: create recovery_action(type=escalate) → recovery_cases.state=human_review → audit_logs
```

## 8. Penanganan False Positive/Negatif

False positive berarti kasus yang sebenarnya dapat dipulihkan tetapi diarahkan ke review atau ditahan. False negative berarti kasus berisiko yang lolos ke recovery otomatis. Prototype tidak memiliki data berlabel produksi sehingga tidak mengklaim nilai false positive/negative tertentu.

### 8.1 Strategi Produk

- Gunakan bahasa “perlu ditinjau” atau “data perlu diperbaiki”, bukan vonis fraud.
- Berikan kesempatan recovery untuk masalah kualitas data yang jelas ketika Fraud Risk rendah.
- Berikan jalur staf pada setiap pesan dan hentikan otomatisasi saat pengguna memintanya.
- Jangan menolak atau menyatakan fraud hanya berdasarkan satu sinyal.
- Untuk sinyal risiko, tahan recovery otomatis dan gunakan human-in-the-loop.
- Simpan alasan, sinyal, respons pengguna, dan keputusan staf sebagai data evaluasi simulasi.

### 8.2 False Positive

Contoh: satu perangkat dipakai beberapa anggota keluarga dan pendaftar memiliki `MANY_APPLICANTS_ONE_DEVICE`.

Mitigasi prototype:

1. Jangan langsung memberi label `possible_identity_fraud_indicator` hanya dari shared device.
2. Tampilkan konteks perangkat kepada staf, bukan kepada pendaftar.
3. Minta klarifikasi atau arahkan ke staf sebelum menahan recovery.
4. Catat hasil review agar rule tidak diperketat tanpa bukti.

### 8.3 False Negative

Contoh: data identitas tampak cocok pada satu unggahan, tetapi terdapat pola perubahan field dan gagal resubmission berulang yang belum ditangkap oleh rule.

Mitigasi prototype:

1. Gunakan kombinasi sinyal dan jangan hanya mengandalkan Recovery Score.
2. Batasi jumlah resubmission otomatis dan jadwalkan review setelah batas simulasi tercapai.
3. Sediakan audit trail dan antrean review untuk inspeksi staf.
4. Jika data baru bertentangan dengan data lama, gunakan `next_action=needs_human_review`; setelah eskalasi, state case menjadi `human_review`.
5. Tambahkan skenario adversarial dummy pada pengujian, tanpa mengklaim cakupan fraud nyata.

### 8.4 Evaluasi Setelah Prototype

Fase lanjutan dapat menyiapkan dataset berlabel dan mengukur precision, recall, false positive rate, false negative rate, waktu penyelesaian recovery, serta proporsi eskalasi. Nilai target dan hasil tidak ditentukan dalam dokumen ini karena belum ada data produksi atau ground truth.

## 9. Asumsi

- Semua pendaftar, hasil KYC, event, percakapan, file, skor, dan label pada prototype adalah data dummy.
- SIMinvest adalah platform nyata, tetapi dokumen ini tidak mengklaim bahwa rule atau model telah tervalidasi pada sistem SIMinvest.
- Ambang macet, bobot score, kategori Fraud Risk, jumlah retry, batas pesan, dan contoh probabilitas adalah simulasi/asumsi.
- `KTP_BLURRY`, `SELFIE_BLURRY`, `NPWP_MISMATCH`, `BANK_INFO_MISMATCH`, `KYC_STUCK`, `APPROVED_NO_FUNDING`, dan `FUNDED_NO_FIRST_TRANSACTION` tersedia sebagai reason code prototype.
- Klasifikasi alasan berasal dari hasil KYC simulasi, seed data, atau event terkontrol; OCR, biometrik, face matching, liveness, dan KYC provider produksi tidak dibangun.
- FraudShield memakai rule-based detection dan dapat memakai Isolation Forest/mock adapter sebagai sinyal tambahan; ia tidak memberikan vonis fraud.
- Logistic Regression untuk peluang pulih hanya opsional dan menghasilkan skor simulasi, bukan jaminan pemulihan.
- Jika model atau AI Agent gagal, rule-based classifier dan fallback template tetap dapat menjalankan alur aman.
- Recovery Score 0–100 dan Fraud Risk low/medium/high adalah format routing prototype, bukan probabilitas, rating risiko resmi, atau standar industri.
- Label `possible_identity_fraud_indicator` hanya untuk internal staf dan tidak diungkap kepada pengguna.
- AI Agent tidak dapat mengubah status, meminta OTP/PIN/password, menjanjikan approval, atau mengirim pesan setelah opt-out.
- WhatsApp yang digunakan adalah WhatsApp Simulator dengan chat UI dan webhook tiruan; integrasi WhatsApp Business API nyata adalah rencana lanjutan yang membutuhkan verifikasi.
- Data KTP/selfie nyata tidak boleh disimpan, dikirim ke AI, atau dimasukkan ke lingkungan hackathon.
- Timestamp berasal dari `funnel_events`; event duplikat, timestamp kosong, atau konflik data harus ditangani sebagai data tidak cukup.
- Recovery Orchestrator adalah pemilik state machine, sedangkan AI Agent hanya menghasilkan pesan/action yang diizinkan.
- Dashboard menampilkan metrik deskriptif dari data simulasi dan tidak boleh diklaim sebagai penurunan CAC, peningkatan conversion, atau performa fraud dunia nyata.
- Keputusan final pada kasus berisiko tetap berada pada staf CS/KYC sesuai proses yang kelak diverifikasi; prototype tidak membuat keputusan hukum atau keputusan produksi.

## 10. Ringkasan Perubahan

| Area | Perubahan kanonik | Hasil pada `DETECTION.md` |
|---|---|---|
| Output FraudShield | Wajib memuat `fraud_risk` selain classification dan signals | Pseudocode, contoh output, matriks routing, dan stub MVP memakai `fraud_risk` dengan nilai `low`, `medium`, atau `high`. |
| Trigger fraud | `IDENTITY_FIELDS_INCONSISTENT` bukan `reason_code` | Trigger dipisahkan sebagai `fraud_trigger_code`; `ReasonCode` tetap hanya berisi alasan recovery seperti `KTP_BLURRY` dan `KYC_STUCK`. |
| Status review | Pisahkan `needs_human_review` dan `human_review` | `needs_human_review` digunakan sebagai classification/`next_action`; setelah eskalasi, `recovery_cases.state` menjadi `human_review`. |
| FraudShield MVP | Routing seed/rule sederhana harus tersedia sejak MVP | Ditambahkan stub untuk APP-006 dan APP-008; FraudShield lengkap/model lanjutan ditunda setelah MVP. |
| AI Agent | Pemetaan prototype ke Meta Business Agent | Kalimat pemetaan Meta Business Agent dipertahankan pada bagian awal dokumen. |
| Recovery Queue | Tidak menggunakan tabel `escalations` | Contoh eskalasi memakai `recovery_actions`, `recovery_cases.state='human_review'`, dan `audit_logs`. |

