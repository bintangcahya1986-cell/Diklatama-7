"""Modul koneksi database SQLite untuk SIP-CBP KPP.

Menyediakan:
- get_db(): koneksi per-request yang disimpan di objek `g` Flask.
- close_db(): menutup koneksi saat context request berakhir (teardown).
- init_db(): membuat/menyegarkan struktur tabel dari database/schema.sql.
- init_app(app): mendaftarkan teardown context pada aplikasi Flask.
"""
import os
import sqlite3

from flask import g

from config import Config


def get_db():
    """Mengambil (atau membuat) koneksi SQLite untuk request berjalan.

    Koneksi disimpan di flask.g agar hanya ada satu koneksi per-request,
    dan baris hasil query dapat diakses berdasarkan nama kolom (sqlite3.Row).
    """
    if "db" not in g:
        conn = sqlite3.connect(Config.DATABASE)
        conn.row_factory = sqlite3.Row
        # SQLite default mematikan foreign key; aktifkan pada setiap koneksi.
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


def close_db(_exc=None):
    """Menutup koneksi database saat context aplikasi berakhir."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Membuat struktur tabel dengan menjalankan database/schema.sql."""
    conn = sqlite3.connect(Config.DATABASE)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        schema_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")
        with open(schema_path, encoding="utf-8") as f:
            conn.executescript(f.read())
        conn.commit()
    finally:
        conn.close()


def init_app(app):
    """Mendaftarkan pembersihan koneksi database pada aplikasi Flask."""
    app.teardown_appcontext(close_db)
