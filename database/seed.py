"""Data awal (seed) untuk SIP-CBP KPP.

Membuat satu akun admin dan satu akun panitia contoh apabila tabel
users masih kosong. Password disimpan sebagai hash werkzeug, bukan teks polos.
"""
from werkzeug.security import generate_password_hash

from database.db import get_db


def seed_data():
    """Mengisi user awal hanya jika tabel users belum berisi data."""
    db = get_db()
    jumlah_user = db.execute("SELECT COUNT(*) AS jumlah FROM users").fetchone()["jumlah"]
    if jumlah_user > 0:
        return

    db.execute(
        "INSERT INTO users (username, password_hash, nama_lengkap, peran) VALUES (?, ?, ?, ?)",
        ("admin", generate_password_hash("admin123"), "Administrator", "admin"),
    )
    db.execute(
        "INSERT INTO users (username, password_hash, nama_lengkap, peran) VALUES (?, ?, ?, ?)",
        ("panitia1", generate_password_hash("panitia123"), "Panitia Contoh", "panitia"),
    )
    db.commit()
