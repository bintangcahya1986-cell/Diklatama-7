"""Konfigurasi dasar aplikasi SIP-CBP KPP.

Menyediakan SECRET_KEY (dibaca dari environment bila tersedia),
lokasi file database SQLite, folder upload logo, dan folder hasil ekspor.
"""
import os

# Direktori dasar proyek (tempat file app.py berada), dipakai agar path absolut.
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Konfigurasi yang dibaca oleh Flask melalui app.config.from_object()."""

    # Kunci sesi Flask. Ganti lewat environment variable SIP_SECRET_KEY saat produksi.
    SECRET_KEY = os.environ.get("SIP_SECRET_KEY", "sip-cbp-kpp-dkac-sugio-kunci-dev-2024")

    # File database SQLite dibuat otomatis di akar proyek.
    DATABASE = os.path.join(BASE_DIR, "sip_cbp.db")

    # Folder untuk file gambar yang diunggah (mis. logo organisasi).
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "img")

    # Folder khusus foto profil peserta.
    FOTO_FOLDER = os.path.join(BASE_DIR, "static", "uploads", "foto")

    # Folder khusus background ID Card.
    BG_FOLDER = os.path.join(BASE_DIR, "static", "uploads", "background")

    # Format dan ukuran file foto yang diizinkan.
    FOTO_EKSTENSI = {"jpg", "jpeg", "png", "webp"}
    FOTO_MAKS_BYTES = 3 * 1024 * 1024  # 3 MB

    # Format dan ukuran background ID Card.
    BG_EKSTENSI = {"jpg", "jpeg", "png", "webp"}
    BG_MAKS_BYTES = 10 * 1024 * 1024  # 10 MB

    # Folder untuk hasil ekspor laporan Excel.
    EXPORT_FOLDER = os.path.join(BASE_DIR, "exports")

    # Folder untuk salinan backup database SQLite.
    BACKUP_FOLDER = os.path.join(BASE_DIR, "backups")
