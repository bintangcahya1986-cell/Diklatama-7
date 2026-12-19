# SIP-CBP KPP

Sistem Informasi Presensi dan Administrasi CBP-KPP DKAC Sugio.
Aplikasi Flask + SQLite berbasis PWA: administrasi dan database anggota,
ID Card QR Code permanen, presensi kegiatan lewat kamera HP atau manual,
laporan, dan ekspor Excel.

Status progres pengembangan ada di [PROGRES.md](PROGRES.md).

## Menjalankan di Windows

```powershell
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python app.py
```

Buka `http://localhost:5000`. Akun awal saat database masih kosong:
`admin`/`admin123` (ganti sebelum dipakai panitia).

## Struktur

- `app.py`, `config.py` — entry point dan konfigurasi.
- `database/` — koneksi, skema, dan data awal SQLite.
- `models/` — query per tabel (anggota, kegiatan, presensi, user, dll.).
- `routes/` — blueprint Flask per fitur.
- `templates/`, `static/` — antarmuka, tema, skrip pemindai QR, aset PWA.
- `scripts/` — uji end-to-end dan pembuatan ikon PWA.
- `exports/`, `backups/` — hasil ekspor Excel dan salinan database.
