"""Uji migrasi aman presensi lama -> presensi per materi.

Membangun database bergaya skema lama (presensi tanpa materi_id dengan
UNIQUE kegiatan+anggota), mengisinya dengan data contoh, lalu menjalankan
init_db dan memastikan seluruh baris lama tetap utuh dan keunikan baru
berjalan per materi.
"""
import os
import sqlite3
import sys
import tempfile

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE)

import config  # noqa: E402

FOLDER = tempfile.mkdtemp(prefix="sip_migrasi_")
BERKAS = os.path.join(FOLDER, "lama.db")
config.Config.DATABASE = BERKAS
config.Config.BACKUP_FOLDER = os.path.join(FOLDER, "backups")

SKEMA_LAMA = """
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    nama_lengkap TEXT NOT NULL,
    peran TEXT NOT NULL DEFAULT 'panitia',
    dibuat_pada TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE anggota (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nomor_identitas TEXT UNIQUE NOT NULL,
    nama_lengkap TEXT NOT NULL,
    status_keanggotaan TEXT NOT NULL DEFAULT 'aktif',
    dibuat_pada TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE kegiatan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nama_kegiatan TEXT NOT NULL,
    tanggal_kegiatan DATE NOT NULL,
    lokasi TEXT,
    keterangan TEXT,
    status TEXT NOT NULL DEFAULT 'terjadwal',
    dibuat_pada TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE qr_tokens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT UNIQUE NOT NULL,
    anggota_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'aktif',
    diterbitkan_pada TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    dinonaktifkan_pada TIMESTAMP,
    diterbitkan_oleh INTEGER
);
CREATE TABLE presensi (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kegiatan_id INTEGER NOT NULL,
    anggota_id INTEGER NOT NULL,
    waktu_presensi TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metode TEXT NOT NULL DEFAULT 'qr',
    dicatat_oleh INTEGER,
    UNIQUE (kegiatan_id, anggota_id)
);
CREATE TABLE aktivitas_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    aktivitas TEXT NOT NULL,
    detail TEXT,
    waktu TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

GAGAL = []


def cek(nama, kondisi):
    print("[{}] {}".format("OK " if kondisi else "GAGAL", nama))
    if not kondisi:
        GAGAL.append(nama)


def main():
    # 1) Bangun database lama berisi data presensi nyata gaya versi sebelumnya.
    conn = sqlite3.connect(BERKAS)
    conn.executescript(SKEMA_LAMA)
    conn.execute("INSERT INTO users (username, password_hash, nama_lengkap, peran) "
                 "VALUES ('admin', 'x', 'Administrator', 'admin')")
    conn.execute("INSERT INTO anggota (nomor_identitas, nama_lengkap) "
                 "VALUES ('CBP-001', 'Peserta Lama')")
    conn.execute("INSERT INTO kegiatan (nama_kegiatan, tanggal_kegiatan, status) "
                 "VALUES ('Kegiatan Lama', '2024-01-10', 'selesai')")
    conn.execute("INSERT INTO presensi (kegiatan_id, anggota_id, metode) "
                 "VALUES (1, 1, 'manual')")
    conn.commit()
    conn.close()

    # 2) Jalankan inisialisasi (migrasi) seperti biasa lewat create_app.
    from app import create_app  # noqa: E402
    app = create_app()
    app.config["TESTING"] = True

    conn = sqlite3.connect(BERKAS)
    kolom = [b[1] for b in conn.execute("PRAGMA table_info(presensi)")]
    cek("kolom materi_id hadir", "materi_id" in kolom)
    cek("kolom status_kehadiran hadir", "status_kehadiran" in kolom)
    baris_lama = conn.execute(
        "SELECT kegiatan_id, anggota_id, metode, status_kehadiran "
        "FROM presensi").fetchall()
    cek("baris presensi lama tetap utuh",
        baris_lama == [(1, 1, "manual", "hadir")])
    cek("user lama tetap utuh",
        conn.execute("SELECT username FROM users").fetchall() == [("admin",)])
    cek("anggota lama tetap utuh",
        conn.execute("SELECT nomor_identitas FROM anggota").fetchall()
        == [("CBP-001",)])
    cek("seed tidak menimpa user lama",
        conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1)
    conn.close()

    # 3) Keunikan baru: satu peserta boleh hadir di banyak materi,
    #    namun tetap ditolak bila duplikat pada materi yang sama.
    from database.db import get_db  # noqa: E402
    with app.app_context():
        db = get_db()
        db.execute("INSERT INTO materi (kegiatan_id, nama_materi, nama_pemateri, "
                   "tanggal_materi, jam_mulai, jam_selesai) VALUES "
                   "(1, 'Materi A', 'Pemateri 1', '2024-01-10', '08:00', '10:00')")
        db.execute("INSERT INTO materi (kegiatan_id, nama_materi, nama_pemateri, "
                   "tanggal_materi, jam_mulai, jam_selesai) VALUES "
                   "(1, 'Materi B', 'Pemateri 2', '2024-01-10', '10:00', '12:00')")
        db.commit()
    client = app.test_client()
    client.post("/auth/login", data={"username": "admin",
                                     "password": "admin123"})
    # Password lama adalah hash tiruan 'x'; seed tidak berjalan karena users
    # sudah terisi, jadi login memakai kredensial lama tidak mungkin. Untuk
    # menguji keunikan presensi, sisipkan sesi login secara langsung.
    with client.session_transaction() as sesi:
        sesi["user_id"] = 1
        sesi["peran"] = "admin"
        sesi["nama_lengkap"] = "Administrator"
    from models import presensi as model_presensi  # noqa: E402
    with app.app_context():
        pertama = model_presensi.catat_presensi(1, 1, materi_id=1)
        duplikat = model_presensi.catat_presensi(1, 1, materi_id=1)
        materi_lain = model_presensi.catat_presensi(1, 1, materi_id=2)
        tingkat_kegiatan = model_presensi.catat_presensi(1, 1, materi_id=None)
        ganda_tingkat = model_presensi.catat_presensi(1, 1, materi_id=None)
    cek("presensi materi pertama tersimpan", pertama)
    cek("presensi ganda pada materi sama ditolak", duplikat is False)
    cek("peserta boleh hadir materi lain", materi_lain)
    cek("presensi tingkat kegiatan lama tetap unik",
        tingkat_kegiatan is False and ganda_tingkat is False)

    print("")
    if GAGAL:
        print("UJI MIGRASI GAGAL: {}".format(", ".join(GAGAL)))
        sys.exit(1)
    print("UJI MIGRASI LOLOS.")


if __name__ == "__main__":
    main()
