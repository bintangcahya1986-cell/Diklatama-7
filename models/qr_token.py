"""Query tabel qr_tokens: penerbitan dan penonaktifan token QR anggota."""
from database.db import get_db


def get_token_aktif_by_anggota(anggota_id):
    """Mengambil token berstatus aktif milik seorang anggota."""
    return get_db().execute(
        "SELECT * FROM qr_tokens WHERE anggota_id = ? AND status = 'aktif' ORDER BY id DESC",
        (anggota_id,),
    ).fetchone()


def create_token(anggota_id, token, diterbitkan_oleh=None):
    """Menerbitkan token baru untuk anggota dan mengembalikan nilainya."""
    db = get_db()
    db.execute(
        "INSERT INTO qr_tokens (token, anggota_id, status, diterbitkan_oleh) "
        "VALUES (?, ?, 'aktif', ?)",
        (token, anggota_id, diterbitkan_oleh),
    )
    db.commit()
    return token


def nonaktifkan_token(token_id):
    """Menonaktifkan token (kartu hilang) agar tidak bisa dipakai memindai."""
    db = get_db()
    db.execute(
        "UPDATE qr_tokens SET status = 'nonaktif', dinonaktifkan_pada = CURRENT_TIMESTAMP "
        "WHERE id = ?",
        (token_id,),
    )
    db.commit()


def get_anggota_by_token(token):
    """Mencari anggota pemilik token aktif; dipakai saat validasi hasil scan QR."""
    return get_db().execute(
        "SELECT a.* FROM qr_tokens t JOIN anggota a ON a.id = t.anggota_id "
        "WHERE t.token = ? AND t.status = 'aktif'",
        (token,),
    ).fetchone()
