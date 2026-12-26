"""Phusion Passenger WSGI entry point — SIP-CBP KPP.

Passenger mencari objek bernama 'application' di file ini.
Aplikasi memakai factory pattern create_app(), jadi factory dipanggil
di sini dan hasilnya disimpan sebagai 'application'.

CARA PENGGUNAAN DI cPanel:
  1. Setup Python App → Application startup file: passenger_wsgi.py
  2. Application Entry point: application
  3. Set environment variable SIP_SECRET_KEY di cPanel Python App

CATATAN:
  - File ini TIDAK mengubah cara kerja app.py
  - app.run() di app.py TIDAK dieksekusi oleh Passenger
  - SSL diurus oleh cPanel/Let's Encrypt, bukan oleh Flask
"""
import sys
import os

# ── Tambahkan direktori proyek ke sys.path ────────────────────────────────
# Diperlukan agar import modul proyek (config, app, dll.) bekerja
# dari direktori mana pun Passenger memulai proses.
_PROYEK = os.path.dirname(os.path.abspath(__file__))
if _PROYEK not in sys.path:
    sys.path.insert(0, _PROYEK)

# ── Pindah ke direktori proyek ───────────────────────────────────────────
# Memastikan path relatif (database, static, templates) selalu benar.
os.chdir(_PROYEK)

# ── Environment variables produksi ──────────────────────────────────────
# WAJIB: set SIP_SECRET_KEY di cPanel → Python App → Environment Variables
# Nilai di bawah ini hanya placeholder — GANTI sebelum deploy.
# Jangan gunakan nilai default ini di produksi.
os.environ.setdefault(
    "SIP_SECRET_KEY",
    "GANTI-INI-DENGAN-STRING-ACAK-MINIMAL-32-KARAKTER"
)

# ── Nonaktifkan debug mode di produksi ──────────────────────────────────
os.environ.setdefault("FLASK_ENV", "production")
os.environ.setdefault("FLASK_DEBUG", "0")

# ── Buat objek WSGI aplikasi ─────────────────────────────────────────────
from app import create_app  # noqa: E402

application = create_app()

# Passenger mengakses 'application' sebagai callable WSGI.
# Tidak ada yang perlu ditambahkan setelah baris ini.
