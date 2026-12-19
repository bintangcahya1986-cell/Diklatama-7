"""Membuat logo placeholder CBP dan KPP (PNG 100x100, hijau dengan teks).

Dijalankan setelah dependensi terpasang:
    python scripts/buat_logo.py
File keluaran: static/img/logo_cbp.png dan static/img/logo_kpp.png,
dipakai template agar path logo selalu tersedia sebelum logo resmi dipasang.
"""
import os

from PIL import Image, ImageDraw

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FOLDER_IMG = os.path.join(BASE_DIR, "static", "img")


def buat_logo(nama_file, teks):
    """Menggambar satu logo placeholder 100x100 piksel berwarna hijau."""
    gambar = Image.new("RGB", (100, 100), color=(34, 139, 58))
    gambar_akhir = ImageDraw.Draw(gambar)
    # Teks diletakkan di tengah gambar dengan perkiraan lebar font default.
    lebar_teks = gambar_akhir.textlength(teks)
    gambar_akhir.text(((100 - lebar_teks) / 2, 42), teks, fill=(255, 255, 255))
    gambar.save(os.path.join(FOLDER_IMG, nama_file), format="PNG")


if __name__ == "__main__":
    os.makedirs(FOLDER_IMG, exist_ok=True)
    buat_logo("logo_cbp.png", "CBP")
    buat_logo("logo_kpp.png", "KPP")
    print("Logo placeholder CBP dan KPP berhasil dibuat.")
