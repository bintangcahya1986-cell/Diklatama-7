"""Query tabel users: autentikasi dan manajemen akun pengguna."""
from werkzeug.security import check_password_hash, generate_password_hash

from database.db import get_db


def get_user_by_id(user_id):
    """Mengambil satu pengguna berdasarkan id."""
    return get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def get_user_by_username(username):
    """Mengambil satu pengguna berdasarkan username (untuk proses login)."""
    return get_db().execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def create_user(username, password, nama_lengkap, peran="panitia"):
    """Membuat pengguna baru; password langsung di-hash sebelum disimpan."""
    db = get_db()
    db.execute(
        "INSERT INTO users (username, password_hash, nama_lengkap, peran) VALUES (?, ?, ?, ?)",
        (username, generate_password_hash(password), nama_lengkap, peran),
    )
    db.commit()


def update_user(user_id, username, nama_lengkap, peran, password=None):
    """Memperbarui data pengguna; password hanya diubah bila diisi."""
    db = get_db()
    if password:
        db.execute(
            "UPDATE users SET username = ?, nama_lengkap = ?, peran = ?, password_hash = ? "
            "WHERE id = ?",
            (username, nama_lengkap, peran, generate_password_hash(password), user_id),
        )
    else:
        db.execute(
            "UPDATE users SET username = ?, nama_lengkap = ?, peran = ? WHERE id = ?",
            (username, nama_lengkap, peran, user_id),
        )
    db.commit()


def delete_user(user_id):
    """Menghapus pengguna berdasarkan id."""
    db = get_db()
    db.execute("DELETE FROM users WHERE id = ?", (user_id,))
    db.commit()


def get_all_users():
    """Mengambil seluruh pengguna, terbaru lebih dulu."""
    return get_db().execute("SELECT * FROM users ORDER BY id").fetchall()


def verify_password(user, password):
    """Memeriksa kecocokan password polos dengan hash tersimpan."""
    return check_password_hash(user["password_hash"], password)
