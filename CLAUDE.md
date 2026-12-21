# SIM Recovery Agent (dengan modul FraudShield)

Prototype hackathon Martech (1Engage x Meta) untuk SIMinvest (Sinar Mas Sekuritas): agen AI di WhatsApp yang memulihkan pendaftar KYC yang macet/ditolak dan memandu ke transaksi pertama.
Semua data adalah simulasi (dummy). Integrasi WhatsApp disimulasikan di web; AI Agent adalah simulasi konsep Meta Business Agent.

## Dokumen acuan (wajib dibaca sebelum coding)
docs/PRD.md, docs/ARCHITECTURE.md, docs/DETECTION.md, docs/API_DATABASE.md, docs/UI_DEMO.md, docs/PLAN.md, docs/DECISIONS.md (jika ada), PROGRESS.md (jika ada)

## Hierarki sumber kebenaran jika dokumen berbeda
- Nama tabel, kolom, endpoint, enum, state: API_DATABASE.md menang.
- Cakupan fitur (apa yang dibuat): PRD.md menang.
- Tampilan: UI_DEMO.md. Logika deteksi: DETECTION.md.
- Konflik di luar hierarki atau berdampak besar: BERHENTI dan tanya dengan format:
  "Konflik: [file A] menyebut X, [file B] menyebut Y. Rekomendasi saya: Z karena ... Pilih?"
- Hal sepele (nama variabel, gaya kode): putuskan sendiri, pilih yang paling sederhana, catat di docs/DECISIONS.md.
- Setelah saya menjawab: perbaiki dokumen yang salah dan catat keputusan di docs/DECISIONS.md (tanggal, konflik, keputusan).

## Aturan kerja
- Kerjakan per tahap kecil; berhenti setelah tiap tahap, tunjukkan cara menjalankan dan mengetesnya.
- Jalankan test dan tunjukkan hasilnya sebelum menyatakan tahap selesai.
- Kode sederhana dan mudah dibaca, komentar singkat pada bagian penting.
- Setelah tiap tahap, jelaskan struktur dan alur kode secara singkat (saya masih belajar).
- Jangan menambah fitur di luar PRD.
- Jangan menaruh API key atau data rahasia di kode; pakai .env dan sediakan .env.example. Pastikan .env masuk .gitignore.
- Di akhir tiap tahap: perbarui PROGRESS.md (selesai, berikutnya, cara menjalankan, masalah terbuka), lalu sarankan pesan commit Git.

## Istilah yang sudah dihapus (jangan dipakai)
staff_review, tabel `escalations`, kyc_results, fraudshield_assessments, tabel conversations/messages, endpoint /conversations/ atau /escalations/, FraudRiskBadge, FunnelSummary, ReasonCard, ChatMessage.
Gunakan nama persis dari API_DATABASE.md dan glossary status di docs.