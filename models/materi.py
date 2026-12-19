"""Query tabel materi: sesi materi dan pemateri di dalam satu kegiatan."""
from database.db import get_db


def get_materi_by_kegiatan(kegiatan_id):
    """Mengambil seluruh materi satu kegiatan terurut tanggal dan jam mulai."""
    return get_db().execute(
        "SELECT * FROM materi WHERE kegiatan_id = ? "
        "ORDER BY tanggal_materi, jam_mulai, id",
        (kegiatan_id,),
    ).fetchall()


def get_materi_by_id(materi_id):
    """Mengambil satu materi berdasarkan id."""
    return get_db().execute(
        "SELECT * FROM materi WHERE id = ?", (materi_id,)
    ).fetchone()


def get_materi_lengkap_by_kegiatan(kegiatan_id):
    """Mengambil materi satu kegiatan beserta nama kegiatan induknya."""
    return get_db().execute(
        "SELECT m.*, k.nama_kegiatan, k.tanggal_kegiatan, k.status "
        "FROM materi m JOIN kegiatan k ON k.id = m.kegiatan_id "
        "WHERE m.kegiatan_id = ? ORDER BY m.tanggal_materi, m.jam_mulai, m.id",
        (kegiatan_id,),
    ).fetchall()


def get_semua_materi_lengkap():
    """Mengambil seluruh materi lintas kegiatan terurut kegiatan dan tanggal."""
    return get_db().execute(
        "SELECT m.*, k.nama_kegiatan, k.tanggal_kegiatan, k.status "
        "FROM materi m JOIN kegiatan k ON k.id = m.kegiatan_id "
        "ORDER BY k.tanggal_kegiatan DESC, m.tanggal_materi, m.jam_mulai, m.id"
    ).fetchall()


def get_materi_lengkap_rentang(dari, sampai):
    """Mengambil materi yang tanggalnya (atau kegiatan induknya) dalam rentang."""
    return get_db().execute(
        "SELECT m.*, k.nama_kegiatan, k.tanggal_kegiatan, k.status "
        "FROM materi m JOIN kegiatan k ON k.id = m.kegiatan_id "
        "WHERE COALESCE(m.tanggal_materi, k.tanggal_kegiatan) BETWEEN ? AND ? "
        "ORDER BY k.tanggal_kegiatan, m.tanggal_materi, m.jam_mulai, m.id",
        (dari, sampai),
    ).fetchall()


def create_materi(kegiatan_id, nama_materi, nama_pemateri=None,
                  tanggal_materi=None, jam_mulai=None, jam_selesai=None,
                  keterangan=None):
    """Menambah materi baru pada sebuah kegiatan dan mengembalikan id-nya."""
    db = get_db()
    cursor = db.execute(
        "INSERT INTO materi (kegiatan_id, nama_materi, nama_pemateri, "
        "tanggal_materi, jam_mulai, jam_selesai, keterangan) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (kegiatan_id, nama_materi, nama_pemateri, tanggal_materi,
         jam_mulai, jam_selesai, keterangan),
    )
    db.commit()
    return cursor.lastrowid


def update_materi(materi_id, nama_materi, nama_pemateri=None,
                  tanggal_materi=None, jam_mulai=None, jam_selesai=None,
                  keterangan=None):
    """Memperbarui data satu materi."""
    db = get_db()
    db.execute(
        "UPDATE materi SET nama_materi = ?, nama_pemateri = ?, tanggal_materi = ?, "
        "jam_mulai = ?, jam_selesai = ?, keterangan = ? WHERE id = ?",
        (nama_materi, nama_pemateri, tanggal_materi, jam_mulai,
         jam_selesai, keterangan, materi_id),
    )
    db.commit()


def delete_materi(materi_id):
    """Menghapus materi; presensi materi itu ikut ter-CASCADE."""
    db = get_db()
    db.execute("DELETE FROM materi WHERE id = ?", (materi_id,))
    db.commit()


def get_jumlah_materi_terlaksana():
    """Menghitung materi pada kegiatan berlangsung/selesai (basis rekap)."""
    row = get_db().execute(
        "SELECT COUNT(*) AS jumlah FROM materi m JOIN kegiatan k "
        "ON k.id = m.kegiatan_id WHERE k.status IN ('berlangsung', 'selesai')"
    ).fetchone()
    return row["jumlah"]
