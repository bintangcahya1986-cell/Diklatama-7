"""Query tabel rundown: jadwal kegiatan DIKLATAMA per hari dan waktu."""
from database.db import get_db


def get_all_rundown():
    """Mengambil seluruh baris rundown terurut tanggal → urutan → waktu mulai."""
    return get_db().execute(
        "SELECT * FROM rundown ORDER BY tanggal, urutan, waktu_mulai, id"
    ).fetchall()


def get_rundown_by_id(rundown_id):
    """Mengambil satu baris rundown berdasarkan id."""
    return get_db().execute(
        "SELECT * FROM rundown WHERE id = ?", (rundown_id,)
    ).fetchone()


def get_rundown_per_hari():
    """Mengambil rundown dikelompokkan per tanggal.

    Mengembalikan list dict: {'tanggal': ..., 'baris': [row, ...]}.
    """
    baris_semua = get_all_rundown()
    hari = {}
    urutan_hari = []
    for baris in baris_semua:
        tgl = baris["tanggal"]
        if tgl not in hari:
            hari[tgl] = []
            urutan_hari.append(tgl)
        hari[tgl].append(baris)
    return [{"tanggal": t, "baris": hari[t]} for t in urutan_hari]


def create_rundown(tanggal, uraian, waktu_mulai=None, waktu_selesai=None,
                   keterangan=None, urutan=0, dibuat_oleh=None):
    """Menambah satu baris rundown; mengembalikan id baru."""
    db = get_db()
    cur = db.execute(
        "INSERT INTO rundown (tanggal, waktu_mulai, waktu_selesai, uraian, "
        "keterangan, urutan, dibuat_oleh) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (tanggal, waktu_mulai or None, waktu_selesai or None,
         uraian, keterangan or None, urutan, dibuat_oleh),
    )
    db.commit()
    return cur.lastrowid


def update_rundown(rundown_id, tanggal, uraian, waktu_mulai=None,
                   waktu_selesai=None, keterangan=None, urutan=0):
    """Memperbarui satu baris rundown."""
    db = get_db()
    db.execute(
        "UPDATE rundown SET tanggal=?, waktu_mulai=?, waktu_selesai=?, "
        "uraian=?, keterangan=?, urutan=? WHERE id=?",
        (tanggal, waktu_mulai or None, waktu_selesai or None,
         uraian, keterangan or None, urutan, rundown_id),
    )
    db.commit()


def delete_rundown(rundown_id):
    """Menghapus satu baris rundown."""
    db = get_db()
    db.execute("DELETE FROM rundown WHERE id = ?", (rundown_id,))
    db.commit()


def rundown_sudah_ada():
    """True bila tabel rundown sudah berisi data (cegah seed berulang)."""
    row = get_db().execute("SELECT COUNT(*) AS n FROM rundown").fetchone()
    return row["n"] > 0
