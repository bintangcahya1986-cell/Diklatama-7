"""Modul koneksi database SQLite untuk SIP-CBP KPP.

Menyediakan:
- get_db(): koneksi per-request yang disimpan di objek `g` Flask.
- close_db(): menutup koneksi saat context request berakhir (teardown).
- init_db(): membuat/mengubah struktur tabel secara aman dari schema.sql,
  termasuk migrasi tabel presensi lama menuju model presensi per materi.
- init_app(app): mendaftarkan teardown context pada aplikasi Flask.
"""
import os
import sqlite3

from flask import g

from config import Config

# Definisi tabel presensi hasil migrasi; harus identik dengan database/schema.sql.
SKEMA_PRESENSI_BARU = """
CREATE TABLE presensi (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kegiatan_id INTEGER NOT NULL,
    materi_id INTEGER,
    anggota_id INTEGER NOT NULL,
    waktu_presensi TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metode TEXT NOT NULL DEFAULT 'qr' CHECK (metode IN ('qr', 'manual')),
    status_kehadiran TEXT NOT NULL DEFAULT 'hadir'
        CHECK (status_kehadiran IN ('hadir', 'izin', 'sakit', 'tidak hadir')),
    dicatat_oleh INTEGER,
    FOREIGN KEY (kegiatan_id) REFERENCES kegiatan(id) ON DELETE CASCADE,
    FOREIGN KEY (materi_id) REFERENCES materi(id) ON DELETE CASCADE,
    FOREIGN KEY (anggota_id) REFERENCES anggota(id) ON DELETE CASCADE,
    FOREIGN KEY (dicatat_oleh) REFERENCES users(id)
)
"""


def get_db():
    """Mengambil (atau membuat) koneksi SQLite untuk request berjalan.

    Koneksi disimpan di flask.g agar hanya ada satu koneksi per-request,
    dan baris hasil query dapat diakses berdasarkan nama kolom (sqlite3.Row).
    """
    if "db" not in g:
        conn = sqlite3.connect(Config.DATABASE)
        conn.row_factory = sqlite3.Row
        # SQLite default mematikan foreign key; aktifkan pada setiap koneksi.
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


def close_db(_exc=None):
    """Menutup koneksi database saat context aplikasi berakhir."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def _kolom_tabel(conn, nama_tabel):
    """Mengembalikan daftar nama kolom sebuah tabel (kosong bila tak ada)."""
    return [baris[1] for baris in conn.execute("PRAGMA table_info({})".format(nama_tabel))]


def _migrasi_presensi(conn):
    """Memigrasi tabel presensi lama ke struktur per materi tanpa kehilangan data.

    Tabel lama membatasi satu baris per (kegiatan, anggota) sehingga satu
    peserta tidak bisa hadir di beberapa materi satu kegiatan. Data lama
    dipertahankan baris demi baris dengan materi_id NULL (presensi tingkat
    kegiatan), lalu keunikan baru dijaga indeks presensi_unik.
    """
    conn.execute("PRAGMA foreign_keys = OFF")
    conn.execute(SKEMA_PRESENSI_BARU.replace(
        "CREATE TABLE presensi", "CREATE TABLE presensi_migrasi", 1))
    kolom_lama = set(_kolom_tabel(conn, "presensi"))
    if "status_kehadiran" in kolom_lama:
        conn.execute(
            "INSERT INTO presensi_migrasi "
            "(kegiatan_id, materi_id, anggota_id, waktu_presensi, metode, "
            " status_kehadiran, dicatat_oleh) "
            "SELECT kegiatan_id, materi_id, anggota_id, waktu_presensi, metode, "
            "       status_kehadiran, dicatat_oleh FROM presensi"
        )
    else:
        conn.execute(
            "INSERT INTO presensi_migrasi "
            "(kegiatan_id, materi_id, anggota_id, waktu_presensi, metode, "
            " status_kehadiran, dicatat_oleh) "
            "SELECT kegiatan_id, NULL, anggota_id, waktu_presensi, metode, "
            "       'hadir', dicatat_oleh FROM presensi"
        )
    conn.execute("DROP TABLE presensi")
    conn.execute("ALTER TABLE presensi_migrasi RENAME TO presensi")
    conn.execute("PRAGMA foreign_keys = ON")


def init_db():
    """Membuat/mengubah struktur tabel dari database/schema.sql dengan aman."""
    conn = sqlite3.connect(Config.DATABASE)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        schema_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")
        with open(schema_path, encoding="utf-8") as f:
            conn.executescript(f.read())

    # Tambah kolom foto bila belum ada (migrasi aman kolom baru).
        kolom_anggota = _kolom_tabel(conn, "anggota")
        if "foto" not in kolom_anggota and kolom_anggota:
            conn.execute("ALTER TABLE anggota ADD COLUMN foto TEXT")

        # Pastikan kolom presensi baru hadir; migrasi penuh bila tabelnya versi lama.
        kolom = _kolom_tabel(conn, "presensi")
        if kolom and "materi_id" not in kolom:
            _migrasi_presensi(conn)
        elif kolom and "status_kehadiran" not in kolom:
            conn.execute(
                "ALTER TABLE presensi ADD COLUMN status_kehadiran TEXT "
                "NOT NULL DEFAULT 'hadir'"
            )

        # Satu peserta hanya satu baris per (kegiatan, materi); NULL dianggap 0
        # sehingga baris tingkat kegiatan pun tetap unik.
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS presensi_unik "
            "ON presensi(kegiatan_id, COALESCE(materi_id, 0), anggota_id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS presensi_materi_idx "
            "ON presensi(materi_id)"
        )
        # Buat tabel rundown bila belum ada.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS rundown (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tanggal DATE NOT NULL,
                waktu_mulai TEXT,
                waktu_selesai TEXT,
                uraian TEXT NOT NULL,
                keterangan TEXT,
                urutan INTEGER DEFAULT 0,
                dibuat_pada TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                dibuat_oleh INTEGER,
                FOREIGN KEY (dibuat_oleh) REFERENCES users(id)
            )
        """)

        # Buat tabel settings bila belum ada (tidak di schema karena
        # schema sudah dijalankan via executescript di atas).
        conn.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY NOT NULL,
                value TEXT,
                diperbarui_pada TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                diperbarui_oleh INTEGER,
                FOREIGN KEY (diperbarui_oleh) REFERENCES users(id)
            )
        """)

        conn.commit()
    finally:
        conn.close()


def init_app(app):
    """Mendaftarkan pembersihan koneksi database pada aplikasi Flask."""
    app.teardown_appcontext(close_db)
