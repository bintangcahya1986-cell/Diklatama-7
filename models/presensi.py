"""Query tabel presensi: pencatatan kehadiran per peserta dan per materi."""
import sqlite3
from datetime import datetime

import pytz

from database.db import get_db

# Status kehadiran yang dapat dicatat panitia pada sebuah sesi materi.
STATUS_KEHADIRAN = ["hadir", "izin", "sakit"]

# Zona waktu server: WIB (Asia/Jakarta, UTC+7).
_TZ_WIB = pytz.timezone("Asia/Jakarta")


def _waktu_wib():
    """Mengembalikan string timestamp saat ini dalam zona WIB (YYYY-MM-DD HH:MM:SS)."""
    return datetime.now(_TZ_WIB).strftime("%Y-%m-%d %H:%M:%S")


def get_presensi_by_kegiatan(kegiatan_id):
    """Mengambil seluruh presensi satu kegiatan beserta data peserta dan materi."""
    return get_db().execute(
        "SELECT p.*, a.nomor_identitas, a.nama_lengkap, a.jenis_kelamin, "
        "       a.nomor_hp, a.jabatan, m.nama_materi, m.nama_pemateri "
        "FROM presensi p "
        "JOIN anggota a ON a.id = p.anggota_id "
        "LEFT JOIN materi m ON m.id = p.materi_id "
        "WHERE p.kegiatan_id = ? ORDER BY p.waktu_presensi",
        (kegiatan_id,),
    ).fetchall()


def get_presensi_by_materi(materi_id):
    """Mengambil seluruh presensi satu materi beserta data pesertanya."""
    return get_db().execute(
        "SELECT p.*, a.nomor_identitas, a.nama_lengkap, a.jenis_kelamin, "
        "       a.nomor_hp, m.nama_materi, m.nama_pemateri, m.tanggal_materi "
        "FROM presensi p "
        "JOIN anggota a ON a.id = p.anggota_id "
        "JOIN materi m ON m.id = p.materi_id "
        "WHERE p.materi_id = ? ORDER BY p.waktu_presensi",
        (materi_id,),
    ).fetchall()


def get_presensi_by_kegiatan_ids(daftar_kegiatan_id):
    """Mengambil presensi beberapa kegiatan sekaligus untuk kebutuhan ekspor."""
    if not daftar_kegiatan_id:
        return []
    tanda = ", ".join(["?"] * len(daftar_kegiatan_id))
    return get_db().execute(
        "SELECT p.*, a.nomor_identitas, a.nama_lengkap, m.nama_materi, "
        "       m.nama_pemateri "
        "FROM presensi p "
        "JOIN anggota a ON a.id = p.anggota_id "
        "LEFT JOIN materi m ON m.id = p.materi_id "
        "WHERE p.kegiatan_id IN ({}) ORDER BY p.waktu_presensi".format(tanda),
        list(daftar_kegiatan_id),
    ).fetchall()


def catat_presensi(kegiatan_id, anggota_id, materi_id=None,
                   status_kehadiran="hadir", metode="qr", dicatat_oleh=None):
    """Mencatat satu kehadiran dengan waktu server WIB; mencegah presensi ganda.

    Mengembalikan True bila baris baru tersimpan, False bila sudah pernah
    tercatat (pelanggaran indeks presensi_unik).
    """
    db = get_db()
    try:
        db.execute(
            "INSERT INTO presensi (kegiatan_id, materi_id, anggota_id, metode, "
            "status_kehadiran, dicatat_oleh, waktu_presensi) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (kegiatan_id, materi_id, anggota_id, metode,
             status_kehadiran, dicatat_oleh, _waktu_wib()),
        )
        db.commit()
        return True
    except sqlite3.IntegrityError:
        db.rollback()
        return False


def cek_presensi_ganda(kegiatan_id, anggota_id, materi_id=None):
    """True bila peserta sudah tercatat pada kegiatan/materi tersebut."""
    row = get_db().execute(
        "SELECT id FROM presensi WHERE kegiatan_id = ? AND anggota_id = ? "
        "AND COALESCE(materi_id, 0) = COALESCE(?, 0)",
        (kegiatan_id, anggota_id, materi_id),
    ).fetchone()
    return row is not None


def get_total_kehadiran():
    """Menghitung seluruh baris presensi berstatus hadir."""
    row = get_db().execute(
        "SELECT COUNT(*) AS jumlah FROM presensi WHERE status_kehadiran = 'hadir'"
    ).fetchone()
    return row["jumlah"]


def get_riwayat_anggota(anggota_id):
    """Mengambil riwayat kehadiran seorang peserta lintas kegiatan dan materi."""
    return get_db().execute(
        "SELECT p.*, k.nama_kegiatan, k.tanggal_kegiatan, k.lokasi, "
        "       m.nama_materi, m.nama_pemateri "
        "FROM presensi p "
        "JOIN kegiatan k ON k.id = p.kegiatan_id "
        "LEFT JOIN materi m ON m.id = p.materi_id "
        "WHERE p.anggota_id = ? ORDER BY k.tanggal_kegiatan DESC, p.waktu_presensi",
        (anggota_id,),
    ).fetchall()
