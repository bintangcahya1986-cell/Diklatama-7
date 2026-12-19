# Progres Pengembangan SIP-CBP KPP

Dokumen ini mencatat status tiap tahap berdasarkan kondisi kode aktual,
bukan asumsi. Perbarui setiap kali satu tahap atau bagian tahap selesai
agar pekerjaan tidak dikerjakan ulang.

## Ringkasan status per tanggal pembaruan terakhir

| Tahap | Status | Catatan |
|---|---|---|
| 1. Perancangan sistem | Selesai | Skema `database/schema.sql` konsisten dengan seluruh fungsi yang diminta. |
| 2. Struktur folder, database, fondasi Flask | Selesai | Factory `app.py`, blueprint terdaftar, `config.py`, `database/` (db, schema, seed), login/logout, dashboard, tema CSS. |
| 3. Implementasi fitur utama | Selesai | CRUD anggota, kegiatan, materi per kegiatan, kelola user admin, halaman backup, QR/ID Card. |
| 4. Integrasi QR, presensi per materi, laporan, ekspor Excel | Selesai | Token QR permanen dipakai lintas materi; presensi QR/manual per materi dengan status hadir/izin/sakit; workbook multi-sheet (Data Peserta, satu sheet per materi, Rekapitulasi); empat pilihan ekspor (semua kegiatan, per kegiatan, per materi, rentang tanggal). |
| 5. PWA pasang di Android | Selesai (lokal) | `static/manifest.webmanifest`, `static/sw.js`, ikon 192/512/maskable, meta PWA di `base.html` dan `login.html`, halaman `/offline`. Butuh HTTPS saat produksi agar bisa dipasang. |
| 6. Pengujian, bug, keamanan, optimasi | Sebagian | `scripts/test_smoke.py` (78 pemeriksaan) dan `scripts/test_migrasi.py` (10 pemeriksaan) lolos penuh. Belum ada uji perangkat Android nyata dan audit keamanan lanjutan. |
| 7. Deployment dan persiapan panitia | Belum mulai | Menunggu keputusan hosting (mis. VPS/Render) dan domain dengan HTTPS. |

## Perubahan penting terakhir (presensi per materi dan Excel)

- Tabel baru `materi` (nama materi, pemateri, tanggal, jam mulai/selesai,
  keterangan) terhubung ke `kegiatan` dengan CASCADE.
- Tabel `presensi` dimigrasi aman di `database/db.py`: kolom `materi_id`
  dan `status_kehadiran` ditambahkan tanpa menghapus baris lama; keunikan
  baru dijaga indeks `presensi_unik` pada (kegiatan, materi, peserta).
  Baris presensi lama tetap hidup sebagai presensi tingkat kegiatan.
- Blueprint baru `routes/materi.py` mengelola CRUD materi; halaman daftar
  materi dapat diakses dari tombol "Materi" pada daftar kegiatan.
- Halaman scan QR kini memilih kegiatan lalu materi (daftar materi dimuat
  lewat `/presensi/materi/<kegiatan_id>`); kartu QR peserta tidak berubah
  antar sesi sehingga cukup dipindai ulang tiap pergantian materi.
- Presensi manual kini per materi dengan pilihan status hadir/izin/sakit.
- `utils/excel.py` membangun workbook profesional: judul di atas, header
  biru tebal dengan border, filter aktif, freeze panes, lebar kolom
  otomatis, nama sheet divalidasi (maks 31 karakter, karakter ilegal
  dibuang, nama ganda diberi nomor), dan nama file
  `Presensi_NamaKegiatan_Tanggal.xlsx`.
- Rekapitulasi dihitung dari baris presensi asli SQLite: jumlah materi,
  hadir, izin, sakit, tidak hadir, dan persentase kehadiran per peserta.

## Yang sudah berjalan (terverifikasi lewat uji otomatis)

- Login/logout dengan password ter-hash; proteksi halaman berbasis session.
- Dashboard statistik: total anggota, kegiatan, kehadiran, ketidakhadiran.
- CRUD anggota: nomor identitas otomatis format `CBP-001`, pencarian,
  detail lengkap, ubah, hapus (presensi dan token ikut ter-CASCADE).
- CRUD kegiatan dengan status `terjadwal/berlangsung/selesai/dibatalkan`.
- Token QR per anggota, halaman QR, gambar `qr.png`, ID Card siap cetak,
  penerbitan ulang token (token lama otomatis nonaktif).
- Presensi QR lewat kamera (Html5Qrcode + `static/js/scan.js`) ke endpoint
  `/presensi/proses` dengan pilihan kegiatan dan materi; presensi manual per
  materi dengan status hadir/izin/sakit; penolakan presensi ganda per materi.
- Manajemen materi per kegiatan (tambah/ubah/hapus) dengan halaman daftar
  materi beserta jumlah hadir tiap sesi.
- Laporan rekap per kegiatan, per materi, dan per peserta; ekspor workbook
  Excel multi-sheet (Data Peserta, sheet per materi, Rekapitulasi) untuk
  seluruh kegiatan, satu kegiatan, satu materi, dan rentang tanggal;
  ditambah ekspor lama: riwayat satu peserta dan rekap seluruh peserta.
- Kelola user (tambah/ubah/hapus, ganti password) khusus admin, termasuk
  penolakan hapus akun sendiri dan username ganda.
- Backup database SQLite ke `backups/` dengan nama bertimestamp dan unduhan
  berkas backup (nama divalidasi terhadap path traversal).
- PWA: manifest, service worker, halaman offline, ikon launcher.

## Sisa pekerjaan berikutnya

1. Uji nyata di HP Android: pasang dari Chrome (menu "Tambahkan ke layar
   utama"), uji kamera pemindaian QR dan presensi manual saat sinyal lemah.
2. Audit keamanan lanjutan: set `SIP_SECRET_KEY` produksi, matikan
   `debug=True` saat produksi, pertimbangkan pembatasan akun setelah beberapa
   login gagal.
3. Deployment: host dengan HTTPS (wajib untuk service worker dan kamera),
   ganti kredensial default (`admin`/`admin123`) sebelum diserahkan ke panitia.
4. Pelatihan singkat panitia: alur tambah anggota, cetak ID Card, ubah status
   kegiatan menjadi "berlangsung", presensi, dan ekspor laporan.

## Cara menjalankan

```powershell
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python app.py                      # buka http://localhost:5000
.\.venv\Scripts\python scripts\test_smoke.py       # uji fitur end-to-end (database sementara)
.\.venv\Scripts\python scripts\test_migrasi.py     # uji migrasi presensi lama ke per materi
.\.venv\Scripts\python scripts\buat_icon.py        # regenerasi ikon PWA bila logo berubah
```

Akun awal (dari `database/seed.py`, hanya saat tabel users kosong):
`admin`/`admin123` dan `panitia1`/`panitia123`.
