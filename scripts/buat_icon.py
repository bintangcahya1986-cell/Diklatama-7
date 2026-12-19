"""Membuat ikon PWA (192/512 px dan maskable 512 px) dari logo CBP.

Logo dipadatkan ke kanvas persegi berlatar putih dengan margin aman sehingga
aman dipakai sebagai ikon launcher Android, termasuk versi maskable.
"""
import os

from PIL import Image

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SUMBER = os.path.join(BASE, "static", "img", "logo_cbp.png")
FOLDER_ICON = os.path.join(BASE, "static", "img", "icons")


def buat_ikon(ukuran, tujuan, rasio_margin):
    """Mengubah ukuran logo ke kanvas persegi dengan margin aman tertentu."""
    logo = Image.open(SUMBER).convert("RGBA")
    sisi_logo = int(ukuran * rasio_margin)
    logo = logo.resize((sisi_logo, sisi_logo), Image.LANCZOS)
    kanvas = Image.new("RGBA", (ukuran, ukuran), (255, 255, 255, 255))
    offset = ((ukuran - sisi_logo) // 2, (ukuran - sisi_logo) // 2)
    kanvas.paste(logo, offset, logo)
    kanvas.convert("RGB").save(tujuan, format="PNG")
    print("Dibuat:", tujuan)


if __name__ == "__main__":
    os.makedirs(FOLDER_ICON, exist_ok=True)
    # Ikon biasa memakai logo besar; maskable butuh margin aman 10% di sekeliling.
    buat_ikon(192, os.path.join(FOLDER_ICON, "icon-192.png"), 0.8)
    buat_ikon(512, os.path.join(FOLDER_ICON, "icon-512.png"), 0.8)
    buat_ikon(512, os.path.join(FOLDER_ICON, "icon-maskable-512.png"), 0.64)
