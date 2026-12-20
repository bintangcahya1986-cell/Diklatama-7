"""Query tabel settings: pengaturan aplikasi berbasis key-value."""
from database.db import get_db

# Kunci untuk background ID Card yang sedang aktif.
KEY_BG_IDCARD = "bg_idcard"


def get_setting(key, default=None):
    """Mengambil satu nilai pengaturan; mengembalikan `default` bila tidak ada."""
    row = get_db().execute(
        "SELECT value FROM settings WHERE key = ?", (key,)
    ).fetchone()
    return row["value"] if row else default


def set_setting(key, value, user_id=None):
    """Menyimpan atau memperbarui satu nilai pengaturan."""
    db = get_db()
    db.execute(
        "INSERT INTO settings (key, value, diperbarui_pada, diperbarui_oleh) "
        "VALUES (?, ?, CURRENT_TIMESTAMP, ?) "
        "ON CONFLICT(key) DO UPDATE SET "
        "  value = excluded.value, "
        "  diperbarui_pada = excluded.diperbarui_pada, "
        "  diperbarui_oleh = excluded.diperbarui_oleh",
        (key, value, user_id),
    )
    db.commit()


def get_bg_idcard():
    """Mengembalikan path relatif background ID Card aktif, atau None."""
    return get_setting(KEY_BG_IDCARD)
