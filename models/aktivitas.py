"""Query tabel aktivitas_log: jejak aktivitas pengguna aplikasi."""
from database.db import get_db


def log_aktivitas(user_id, aktivitas, detail=None):
    """Menyimpan satu baris catatan aktivitas pengguna."""
    db = get_db()
    db.execute(
        "INSERT INTO aktivitas_log (user_id, aktivitas, detail) VALUES (?, ?, ?)",
        (user_id, aktivitas, detail),
    )
    db.commit()


def get_recent_aktivitas(limit=10):
    """Mengambil aktivitas terbaru beserta nama penggunanya."""
    return get_db().execute(
        "SELECT al.*, u.nama_lengkap FROM aktivitas_log al "
        "LEFT JOIN users u ON u.id = al.user_id "
        "ORDER BY al.waktu DESC LIMIT ?",
        (limit,),
    ).fetchall()
