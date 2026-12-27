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


def _anggota_nomor_masih_unique(conn):
    """True bila kolom nomor_identitas pada tabel anggota masih UNIQUE."""
    # PRAGMA index_list mengembalikan indeks termasuk yang implicit dari UNIQUE.
    for idx in conn.execute("PRAGMA index_list(anggota)"):
        # idx[2] = unique (kolom ke-2, integer 0/1) — akses posisional karena
        # koneksi ini mungkin belum memakai row_factory.
        if idx[2]:
            info = conn.execute(
                "PRAGMA index_info({})".format(idx[1])).fetchall()
            kolom_idx = [i[2] for i in info]  # i[2] = nama kolom
            if kolom_idx == ["nomor_identitas"]:
                return True
    # Fallback: baca DDL tabel langsung.
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='anggota'"
    ).fetchone()
    if row:
        ddl = (row[0] or "")
        for baris in ddl.splitlines():
            if "nomor_identitas" in baris.lower() and "unique" in baris.lower():
                return True
    return False


def _migrasi_hapus_unique_nomor_identitas(conn):
    """Hapus UNIQUE constraint pada nomor_identitas secara aman (idempoten).

    SQLite tidak mendukung ALTER TABLE DROP CONSTRAINT, sehingga satu-satunya
    cara adalah rebuild tabel. Langkah:
    1. Periksa apakah UNIQUE masih ada — bila tidak, langsung keluar.
    2. Nonaktifkan foreign_keys sementara.
    3. Buat tabel anggota_mig tanpa UNIQUE.
    4. Salin seluruh data.
    5. Hapus tabel lama, rename tabel baru.
    6. Aktifkan kembali foreign_keys dan verifikasi integritas.
    Migrasi aman dijalankan berulang kali karena langkah 1 mencegah
    eksekusi bila UNIQUE sudah tidak ada.
    """
    if not _anggota_nomor_masih_unique(conn):
        return   # sudah dimigrasikan sebelumnya

    conn.execute("PRAGMA foreign_keys = OFF")

    # Baca DDL tabel asli untuk mendapatkan seluruh kolom
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='anggota'"
    ).fetchone()
    if row is None:
        conn.execute("PRAGMA foreign_keys = ON")
        return

    # Buat tabel sementara tanpa UNIQUE pada nomor_identitas
    conn.execute("""
        CREATE TABLE anggota_mig (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nomor_identitas TEXT NOT NULL,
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
            foto TEXT,
            dibuat_pada TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Kolom yang pasti ada di tabel asli
    kolom_ada = set(_kolom_tabel(conn, "anggota"))
    kolom_tujuan = [
        "id", "nomor_identitas", "nama_lengkap", "jenis_kelamin",
        "tempat_lahir", "tanggal_lahir", "alamat", "nomor_hp",
        "jabatan", "asal_ranting", "jenjang_kaderisasi", "tahun_gabung",
        "status_keanggotaan", "dibuat_pada",
    ]
    # foto mungkin belum ada di database sangat lama
    if "foto" in kolom_ada:
        kolom_tujuan.append("foto")

    kolom_str = ", ".join(kolom_tujuan)
    conn.execute(
        "INSERT INTO anggota_mig ({}) SELECT {} FROM anggota".format(
            kolom_str, kolom_str)
    )

    conn.execute("DROP TABLE anggota")
    conn.execute("ALTER TABLE anggota_mig RENAME TO anggota")
    conn.execute("PRAGMA foreign_keys = ON")

    # Verifikasi integritas foreign key setelah migrasi
    hasil = conn.execute("PRAGMA foreign_key_check(anggota)").fetchall()
    if hasil:
        raise RuntimeError(
            "Pelanggaran foreign key setelah migrasi hapus UNIQUE: {}".format(hasil))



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

        # Migrasi: hapus UNIQUE pada nomor_identitas bila masih ada.
        # SQLite tidak mendukung DROP CONSTRAINT secara langsung; cara aman
        # adalah rebuild tabel hanya jika nomor_identitas masih UNIQUE.
        _migrasi_hapus_unique_nomor_identitas(conn)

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
