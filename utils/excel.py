"""Utilitas ekspor laporan ke Microsoft Excel (.xlsx) memakai openpyxl.

Implementasi penuh (rekap per kegiatan, riwayat anggota, rekap bulanan dan
tahunan) dikerjakan pada tahap laporan; modul ini disiapkan sejak awal agar
struktur folder lengkap.
"""
import os

from config import Config


def export_path(nama_file):
    """Mengembalikan path absolut file ekspor di folder exports/."""
    return os.path.join(Config.EXPORT_FOLDER, nama_file)
