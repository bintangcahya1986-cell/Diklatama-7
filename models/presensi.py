"""Query tabel presensi: pencatatan dan riwayat kehadiran anggota."""
from database.db import get_db


def get_presensi_by_kegiatan(kegiatan_id):
    """Mengambil seluruh presensi satu kegiatan beserta identitas anggotanya."""
    return get_db().execute(
        "SELECT p.*, a.nomor_identitas, a.nama_lengkap, a.jabatan "
        "FROM presensi p JOIN anggota a ON a.id = p.anggota_id "
        "WHERE p.kegiatan_id = ? ORDER BY p.waktu_presensi",
        (kegiatan_id,),
    ).fetchall()


def catat_presensi(kegiatan_id, anggota_id, metode="qr", dicatat_oleh=None):
    """Mencatat satu kehadiran; UNIQUE(kegiatan_id, anggota_id) mencegah ganda."""
    db = get_db()
    db.execute(
        "INSERT INTO presensi (kegiatan_id, anggota_id, metode, dicatat_oleh) "
        "VALUES (?, ?, ?, ?)",
        (kegiatan_id, anggota_id, metode, dicatat_oleh),
    )
    db.commit()


def cek_presensi_ganda(kegiatan_id, anggota_id):
    """Mengembalikan True bila anggota sudah tercatat pada kegiatan tersebut."""
    row = get_db().execute(
        "SELECT id FROM presensi WHERE kegiatan_id = ? AND anggota_id = ?",
        (kegiatan_id, anggota_id),
    ).fetchone()
    return row is not None


def get_total_kehadiran():
    """Menghitung seluruh baris presensi (total kehadiran seluruh kegiatan)."""
    row = get_db().execute("SELECT COUNT(*) AS jumlah FROM presensi").fetchone()
    return row["jumlah"]


def get_riwayat_anggota(anggota_id):
    """Mengambil riwayat kehadiran seorang anggota lintas kegiatan."""
    return get_db().execute(
        "SELECT p.*, k.nama_kegiatan, k.tanggal_kegiatan, k.lokasi "
        "FROM presensi p JOIN kegiatan k ON k.id = p.kegiatan_id "
        "WHERE p.anggota_id = ? ORDER BY k.tanggal_kegiatan DESC",
        (anggota_id,),
    ).fetchall()
