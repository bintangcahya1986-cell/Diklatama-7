"""Utilitas token dan gambar QR code untuk ID Card anggota.

Token QR adalah string acak 32 karakter hex sehingga tidak memuat
informasi pribadi anggota apa pun.
"""
import io
import secrets

from flask import send_file

from models import qr_token


def generate_token():
    """Membuat token acak 32 karakter hex untuk satu ID Card."""
    return secrets.token_hex(16)


def issue_token(anggota_id, diterbitkan_oleh=None):
    """Menerbitkan token baru; token aktif lama anggota dinonaktifkan."""
    lama = qr_token.get_token_aktif_by_anggota(anggota_id)
    if lama is not None:
        qr_token.nonaktifkan_token(lama["id"])
    return qr_token.create_token(anggota_id, generate_token(), diterbitkan_oleh)


def render_qr_png(token):
    """Membuat gambar QR code (PNG) dari token dan mengembalikannya sebagai respons."""
    import qrcode  # diimpor di sini agar aplikasi tetap bisa jalan tanpa pustaka QR

    img = qrcode.make(token)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return send_file(buffer, mimetype="image/png", download_name="qr_{}.png".format(token[:8]))


def resolve_token(token):
    """Mencari anggota pemilik token aktif; None bila token tidak dikenal."""
    token = (token or "").strip()
    if not token:
        return None
    return qr_token.get_anggota_by_token(token)
