-- Skema database SIP-CBP KPP (SQLite).
-- Dijalankan oleh database/db.py saat inisialisasi aplikasi.

PRAGMA foreign_keys = ON;

-- Pengguna aplikasi (admin & panitia) dengan password ter-hash.
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    nama_lengkap TEXT NOT NULL,
    peran TEXT NOT NULL DEFAULT 'panitia' CHECK (peran IN ('admin', 'panitia')),
    dibuat_pada TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Data anggota CBP-KPP DKAC Sugio.
-- nomor_identitas berformat CBP-001, CBP-002, dst; unik dan permanen.
CREATE TABLE IF NOT EXISTS anggota (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nomor_identitas TEXT UNIQUE NOT NULL,
    nama_lengkap TEXT NOT NULL,
    jenis_kelamin TEXT CHECK (jenis_kelamin IN ('L', 'P')),
    tempat_lahir TEXT,
    tanggal_lahir DATE,
    alamat TEXT,
    nomor_hp TEXT,
    jabatan TEXT,
    asal_ranting TEXT,
    jenjang_kaderisasi TEXT,
    tahun_gabung INTEGER,
    status_keanggotaan TEXT NOT NULL DEFAULT 'aktif'
        CHECK (status_keanggotaan IN ('aktif', 'nonaktif')),
    dibuat_pada TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Token QR anggota: acak 32 karakter hex, terpisah dari nomor identitas.
CREATE TABLE IF NOT EXISTS qr_tokens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT UNIQUE NOT NULL,
    anggota_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'aktif' CHECK (status IN ('aktif', 'nonaktif')),
    diterbitkan_pada TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    dinonaktifkan_pada TIMESTAMP,
    diterbitkan_oleh INTEGER,
    FOREIGN KEY (anggota_id) REFERENCES anggota(id) ON DELETE CASCADE,
    FOREIGN KEY (diterbitkan_oleh) REFERENCES users(id)
);

-- Kegiatan organisasi.
CREATE TABLE IF NOT EXISTS kegiatan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nama_kegiatan TEXT NOT NULL,
    tanggal_kegiatan DATE NOT NULL,
    lokasi TEXT,
    keterangan TEXT,
    status TEXT NOT NULL DEFAULT 'terjadwal'
        CHECK (status IN ('terjadwal', 'berlangsung', 'selesai', 'dibatalkan')),
    dibuat_pada TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Presensi anggota pada kegiatan; satu anggota hanya satu baris per kegiatan.
CREATE TABLE IF NOT EXISTS presensi (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kegiatan_id INTEGER NOT NULL,
    anggota_id INTEGER NOT NULL,
    waktu_presensi TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metode TEXT NOT NULL DEFAULT 'qr' CHECK (metode IN ('qr', 'manual')),
    dicatat_oleh INTEGER,
    FOREIGN KEY (kegiatan_id) REFERENCES kegiatan(id) ON DELETE CASCADE,
    FOREIGN KEY (anggota_id) REFERENCES anggota(id) ON DELETE CASCADE,
    FOREIGN KEY (dicatat_oleh) REFERENCES users(id),
    UNIQUE (kegiatan_id, anggota_id)
);

-- Jejak aktivitas pengguna untuk kebutuhan audit dan dashboard.
CREATE TABLE IF NOT EXISTS aktivitas_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    aktivitas TEXT NOT NULL,
    detail TEXT,
    waktu TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
