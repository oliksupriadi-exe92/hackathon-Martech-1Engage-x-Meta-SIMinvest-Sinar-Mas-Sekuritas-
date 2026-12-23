# Architectural & Implementation Decisions

Catatan keputusan teknis dan penyelesaian konflik dokumen untuk prototype **SIM Recovery Agent (dengan Modul FraudShield)**.

| Tanggal | Konteks / Konflik | Keputusan | Alasan |
|---|---|---|---|
| 2026-12-23 | Tahap 6: `seed.sql` pakai `ON CONFLICT DO NOTHING`, sehingga state yang berubah selama demo (opted_out, recovery state, dll.) tidak kembali ke awal saat reseed; PRD/Tahap 6 mengharuskan reset data demo ke kondisi awal | Tambah `restore_demo_state()` di `backend/app/demo_reset.py` dengan UPDATE eksplisit 4 recovery case (CASE-005/006/007/008) dan 4 applicant (APP-005/006/007/008) ke nilai seed setelah `run_seed()`, plus endpoint `POST /api/v1/demo/reset` dengan role `admin_marketing` | Mengubah `seed.sql` ke `ON CONFLICT DO UPDATE` berisiko conflict/duplikasi di tabel lain; restore eksplisit lebih aman, terpisah dari seed, dan bisa diverifikasi per baris |
