"""Query tabel kegiatan: CRUD kegiatan organisasi."""
from database.db import get_db


def get_all_kegiatan():
    """Mengambil seluruh kegiatan terurut tanggal terbaru."""
    return get_db().execute(
        "SELECT * FROM kegiatan ORDER BY tanggal_kegiatan DESC, id DESC"
    ).fetchall()


def get_kegiatan_by_id(kegiatan_id):
    """Mengambil satu kegiatan berdasarkan id."""
    return get_db().execute("SELECT * FROM kegiatan WHERE id = ?", (kegiatan_id,)).fetchone()


def create_kegiatan(nama_kegiatan, tanggal_kegiatan, lokasi=None, keterangan=None,
                    status="terjadwal"):
    """Menambah kegiatan baru dan mengembalikan id-nya."""
    db = get_db()
    cursor = db.execute(
        "INSERT INTO kegiatan (nama_kegiatan, tanggal_kegiatan, lokasi, keterangan, status) "
        "VALUES (?, ?, ?, ?, ?)",
        (nama_kegiatan, tanggal_kegiatan, lokasi, keterangan, status),
    )
    db.commit()
    return cursor.lastrowid


def update_kegiatan(kegiatan_id, nama_kegiatan, tanggal_kegiatan, lokasi=None,
                   keterangan=None, status="terjadwal"):
    """Memperbarui data kegiatan."""
    db = get_db()
    db.execute(
        "UPDATE kegiatan SET nama_kegiatan = ?, tanggal_kegiatan = ?, lokasi = ?, "
        "keterangan = ?, status = ? WHERE id = ?",
        (nama_kegiatan, tanggal_kegiatan, lokasi, keterangan, status, kegiatan_id),
    )
    db.commit()


def delete_kegiatan(kegiatan_id):
    """Menghapus kegiatan; presensi terkait ikut ter-CASCADE."""
    db = get_db()
    db.execute("DELETE FROM kegiatan WHERE id = ?", (kegiatan_id,))
    db.commit()


def get_jumlah_kegiatan_terlaksana():
    """Menghitung kegiatan berlangsung/selesai (dasar hitung ketidakhadiran)."""
    row = get_db().execute(
        "SELECT COUNT(*) AS jumlah FROM kegiatan "
        "WHERE status IN ('berlangsung', 'selesai')"
    ).fetchone()
    return row["jumlah"]


def get_kegiatan_berlangsung():
    """Mengambil kegiatan berstatus berlangsung (untuk halaman pemindaian QR)."""
    return get_db().execute(
        "SELECT * FROM kegiatan WHERE status = 'berlangsung' ORDER BY tanggal_kegiatan DESC"
    ).fetchall()
