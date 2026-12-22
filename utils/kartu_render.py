"""Renderer tunggal Kartu Peserta CBP-KPP DKAC Sugio.

Satu fungsi render_kartu_png() menghasilkan PNG via Pillow.
PDF dan preview HTML memakai PNG yang sama sehingga ketiga format identik.

Ukuran kanvas: 1181 x 1670 px @ 150 dpi ≈ proporsional B2 portrait (500x707 mm).
"""
import io
import os
import math

from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

from config import Config

# ── Ukuran kanvas @ 150 dpi — proporsional B2 portrait (500 × 707 mm)
# 500 mm / 25.4 * 150 dpi = 2953 px lebar
# 707 mm / 25.4 * 150 dpi = 4173 px tinggi
_DPI = 150
W  = int(500 / 25.4 * _DPI)   # 2952
H  = int(707 / 25.4 * _DPI)   # 4173
CX = W // 2

# ── Warna ────────────────────────────────────────────────────
C_HDR_BG  = (7, 26, 12)
C_HIJAU   = (27, 107, 44)
C_EMAS    = (212, 170, 0)
C_PUTIH   = (255, 255, 255)
C_ABU     = (158, 170, 160)
C_NAMA_BG = (255, 255, 255, 200)   # kotak nama semi-transparan
C_TEKS_H  = (184, 224, 188)
C_TEKS_D  = (7, 26, 12)
C_TEKS_G  = (100, 100, 100)


# ── Helpers ──────────────────────────────────────────────────
# ── Skala relatif: semua angka piksel ditulis pada resolusi 1181×1670
# lalu dikalikan _S agar cocok di kanvas 2952×4173.
_S = W / 1181   # ≈ 2.499


def _sp(v):
    """Scale piksel: angka hardcoded (basis 1181px) → piksel aktual."""
    return int(round(v * _S))


def _base():
    return os.path.dirname(Config.DATABASE)


def _static(*parts):
    return os.path.join(_base(), "static", *parts)


def _buka_pil(rel_path):
    if not rel_path:
        return None
    p = _static(rel_path)
    if os.path.isfile(p):
        try:
            return Image.open(p).convert("RGBA")
        except Exception:
            return None
    return None


def _logo_pil(nama):
    p = _static("img", nama)
    if os.path.isfile(p):
        try:
            return Image.open(p).convert("RGBA")
        except Exception:
            return None
    return None


def _buat_qr_pil(token_nilai, size_px):
    import qrcode
    qr = qrcode.QRCode(version=None,
                        error_correction=qrcode.constants.ERROR_CORRECT_H,
                        box_size=10, border=3)
    qr.add_data(token_nilai)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    return img.resize((size_px, size_px), Image.LANCZOS)


def _font(bold=False, size=40):
    """Coba muat font sistem; fallback ke default Pillow."""
    kandidat_bold   = ["arialbd.ttf", "DejaVuSans-Bold.ttf",
                        "LiberationSans-Bold.ttf", "NotoSans-Bold.ttf"]
    kandidat_normal = ["arial.ttf", "DejaVuSans.ttf",
                        "LiberationSans-Regular.ttf", "NotoSans-Regular.ttf"]
    for nama in (kandidat_bold if bold else kandidat_normal):
        try:
            return ImageFont.truetype(nama, size)
        except OSError:
            continue
    # Fallback: default bitmap (ukuran diabaikan)
    return ImageFont.load_default()


def _lingkaran_mask(size):
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size - 1, size - 1], fill=255)
    return mask


def _tempel_tengah(kanvas, gambar, y_top):
    """Tempel gambar (RGBA) di tengah horizontal pada y_top."""
    x = (kanvas.width - gambar.width) // 2
    kanvas.paste(gambar, (x, y_top), gambar if gambar.mode == "RGBA" else None)


# ════════════════════════════════════════════════════════════
#  FUNGSI UTAMA
# ════════════════════════════════════════════════════════════
def render_kartu_png(item_anggota, token_nilai, path_foto=None,
                     path_background=None):
    """Render Kartu Peserta sebagai PNG dan kembalikan BytesIO.

    Layout (atas ke bawah):
      Header logo → Foto lingkaran besar → Kotak nama → QR Code
      → Label PESERTA → Footer nama kegiatan
    """
    keys = item_anggota.keys() if hasattr(item_anggota, "keys") else []

    def col(nama, default=""):
        v = item_anggota[nama] if nama in keys else None
        if v is None or str(v).strip() in ("", "-", "None"):
            return default
        return str(v).strip()

    nama_lengkap = col("nama_lengkap")
    nomor        = col("nomor_identitas")
    jabatan      = col("jabatan")

    # ── 0. Kanvas ────────────────────────────────────────────
    kanvas = Image.new("RGBA", (W, H), C_HDR_BG + (255,))

    # ── 1. Background ────────────────────────────────────────
    bg = _buka_pil(path_background)
    if bg:
        bg = bg.resize((W, H), Image.LANCZOS).convert("RGBA")
        kanvas = Image.alpha_composite(kanvas, bg)
    else:
        grad = Image.new("RGBA", (W, H))
        gd   = ImageDraw.Draw(grad)
        for yy in range(H):
            t = yy / H
            r = int(7  + (20 - 7)  * (1 - t))
            g = int(26 + (40 - 26) * (1 - abs(t - 0.5) * 2))
            b = int(12 + (15 - 12) * t)
            gd.line([(0, yy), (W, yy)], fill=(r, g, b, 255))
        kanvas = Image.alpha_composite(kanvas, grad)

    draw = ImageDraw.Draw(kanvas, "RGBA")

    # ── 2. Header strip ──────────────────────────────────────
    HDR_H  = _sp(140)
    LOGO_SZ = _sp(100)
    LOGO_MG = _sp(60)
    BW_HDR  = _sp(5)

    draw.rectangle([0, 0, W, HDR_H], fill=C_HDR_BG + (235,))
    draw.line([(0, HDR_H), (W, HDR_H)], fill=C_EMAS + (255,), width=BW_HDR)

    logo_cbp = _logo_pil("logo_cbp.png")
    logo_kpp = _logo_pil("logo_kpp.png")
    LOGO_Y   = (HDR_H - LOGO_SZ) // 2
    if logo_cbp:
        lc = logo_cbp.resize((LOGO_SZ, LOGO_SZ), Image.LANCZOS)
        kanvas.paste(lc, (LOGO_MG, LOGO_Y), lc)
    if logo_kpp:
        lk = logo_kpp.resize((LOGO_SZ, LOGO_SZ), Image.LANCZOS)
        kanvas.paste(lk, (W - LOGO_MG - LOGO_SZ, LOGO_Y), lk)

    fn_org = _font(bold=True,  size=_sp(68))
    fn_sub = _font(bold=False, size=_sp(36))
    fn_jdl = _font(bold=True,  size=_sp(28))
    draw = ImageDraw.Draw(kanvas, "RGBA")
    _tc = lambda f, t, c, y: draw.text((CX, y), t, font=f, fill=c, anchor="mm")
    _tc(fn_org, "CBP-KPP",        C_PUTIH,  HDR_H // 2 - _sp(22))
    _tc(fn_sub, "DKAC Sugio",     C_TEKS_H, HDR_H // 2 + _sp(18))
    _tc(fn_jdl, "KARTU  PESERTA", C_EMAS,   HDR_H // 2 + _sp(50))

    # ── 3. Foto lingkaran besar ───────────────────────────────
    FOTO_D  = _sp(460)
    FOTO_Y  = HDR_H + _sp(80)
    foto_x0 = CX - FOTO_D // 2
    foto_y0 = FOTO_Y
    foto_cx = CX
    foto_cy = FOTO_Y + FOTO_D // 2

    # Bayangan
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse(
        [foto_x0 - _sp(10), foto_y0 + _sp(10),
         foto_x0 + FOTO_D + _sp(10), foto_y0 + FOTO_D + _sp(10)],
        fill=(0, 0, 0, 80))
    shadow = shadow.filter(ImageFilter.GaussianBlur(_sp(20)))
    kanvas = Image.alpha_composite(kanvas, shadow)

    # Bingkai emas
    BW_FOTO = _sp(10)
    bingkai = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(bingkai).ellipse(
        [foto_x0 - BW_FOTO, foto_y0 - BW_FOTO,
         foto_x0 + FOTO_D + BW_FOTO, foto_y0 + FOTO_D + BW_FOTO],
        fill=C_EMAS + (255,))
    kanvas = Image.alpha_composite(kanvas, bingkai)
    draw = ImageDraw.Draw(kanvas, "RGBA")

    mask_foto = _lingkaran_mask(FOTO_D)
    foto = _buka_pil(path_foto)
    if foto:
        foto = ImageOps.fit(foto.convert("RGB"), (FOTO_D, FOTO_D), Image.LANCZOS)
        kanvas.paste(foto, (foto_x0, foto_y0), mask_foto)
    else:
        ph = Image.new("RGB", (FOTO_D, FOTO_D), (200, 210, 200))
        fd = ImageDraw.Draw(ph)
        fn_ph = _font(bold=True, size=_sp(48))
        fd.text((FOTO_D // 2, FOTO_D // 2 - _sp(10)), "Foto",
                font=fn_ph, fill=(130, 150, 130), anchor="mm")
        fd.text((FOTO_D // 2, FOTO_D // 2 + _sp(40)), "belum tersedia",
                font=fn_ph, fill=(130, 150, 130), anchor="mm")
        kanvas.paste(ph, (foto_x0, foto_y0), mask_foto)
    draw = ImageDraw.Draw(kanvas, "RGBA")

    # ── 4. Kotak nama ────────────────────────────────────────
    NAMA_Y   = FOTO_Y + FOTO_D + _sp(50)
    KOTAK_H  = _sp(100)
    KOTAK_MG = _sp(60)

    kotak = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(kotak).rounded_rectangle(
        [KOTAK_MG, NAMA_Y, W - KOTAK_MG, NAMA_Y + KOTAK_H],
        radius=_sp(12), fill=(255, 255, 255, 210))
    kanvas = Image.alpha_composite(kanvas, kotak)
    draw = ImageDraw.Draw(kanvas, "RGBA")

    fn_nama_sz = _sp(56)
    if len(nama_lengkap) > 22:
        fn_nama_sz = max(_sp(36), int(_sp(56) * 22 / len(nama_lengkap)))
    fn_nama = _font(bold=True, size=fn_nama_sz)
    draw.text((CX, NAMA_Y + KOTAK_H // 2), nama_lengkap,
              font=fn_nama, fill=C_TEKS_D, anchor="mm")

    fn_nomor = _font(bold=False, size=_sp(36))
    draw.text((CX, NAMA_Y + KOTAK_H + _sp(36)), nomor,
              font=fn_nomor, fill=C_EMAS, anchor="mm")

    kursor_y = NAMA_Y + KOTAK_H + _sp(80)
    if jabatan:
        fn_jab = _font(bold=False, size=_sp(34))
        draw.text((CX, kursor_y), jabatan, font=fn_jab, fill=C_TEKS_H, anchor="mm")
        kursor_y += _sp(52)

    # ── 5. QR Code ───────────────────────────────────────────
    QR_Y    = kursor_y + _sp(30)
    QR_SZ   = _sp(360)
    QR_PAD  = _sp(20)
    QR_FULL = QR_SZ + 2 * QR_PAD

    qr_x0 = CX - QR_FULL // 2
    qr_y0 = QR_Y
    qr_kotak = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(qr_kotak).rounded_rectangle(
        [qr_x0, qr_y0, qr_x0 + QR_FULL, qr_y0 + QR_FULL],
        radius=_sp(10), fill=(255, 255, 255, 240),
        outline=C_EMAS + (255,), width=_sp(8))
    kanvas = Image.alpha_composite(kanvas, qr_kotak)
    draw = ImageDraw.Draw(kanvas, "RGBA")

    qr_img = _buat_qr_pil(token_nilai, QR_SZ)
    kanvas.paste(qr_img, (qr_x0 + QR_PAD, qr_y0 + QR_PAD))
    draw = ImageDraw.Draw(kanvas, "RGBA")

    fn_scan = _font(bold=True, size=_sp(36))
    draw.text((CX, qr_y0 + QR_FULL + _sp(36)),
              "SCAN UNTUK PRESENSI", font=fn_scan, fill=C_EMAS, anchor="mm")

    # ── 6. Label PESERTA ─────────────────────────────────────
    PESERTA_Y = qr_y0 + QR_FULL + _sp(100)
    fn_pst = _font(bold=True, size=_sp(100))
    draw.text((CX + _sp(3), PESERTA_Y + _sp(3)), "PESERTA",
              font=fn_pst, fill=(0, 0, 0, 100), anchor="mm")
    draw.text((CX, PESERTA_Y), "PESERTA",
              font=fn_pst, fill=C_PUTIH, anchor="mm")

    # ── 7. Footer ────────────────────────────────────────────
    FTR_H = _sp(110)
    ftr_y = H - FTR_H
    draw.rectangle([0, ftr_y, W, H], fill=C_HDR_BG + (240,))
    draw.line([(0, ftr_y), (W, ftr_y)], fill=C_EMAS + (255,), width=_sp(5))

    fn_ftr = _font(bold=True, size=_sp(46))
    draw.text((CX, ftr_y + FTR_H // 2),
              "DIKLATAMA VII CBP-KPP DKAC Sugio",
              font=fn_ftr, fill=C_EMAS, anchor="mm")

    # ── Simpan (dengan metadata dpi agar viewer tahu skala fisik) ──
    final = kanvas.convert("RGB")
    buf = io.BytesIO()
    final.save(buf, format="PNG", dpi=(_DPI, _DPI), optimize=True)
    buf.seek(0)
    return buf


# ════════════════════════════════════════════════════════════
#  EKSPOR PDF (PNG dikemas ke halaman B2)
# ════════════════════════════════════════════════════════════
def render_kartu_pdf(item_anggota, token_nilai, path_foto=None,
                      path_background=None):
    """Ekspor Kartu Peserta sebagai PDF B2 portrait (PNG dimasukkan ke halaman)."""
    from reportlab.lib.units import mm
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas as rl_canvas

    # Render PNG dulu
    png_buf = render_kartu_png(item_anggota, token_nilai,
                                path_foto, path_background)

    nomor = ""
    keys  = item_anggota.keys() if hasattr(item_anggota, "keys") else []
    if "nomor_identitas" in keys:
        nomor = str(item_anggota["nomor_identitas"]).strip()

    PG_W_mm, PG_H_mm = 500.0, 707.0
    PG_W_pt = PG_W_mm * mm
    PG_H_pt = PG_H_mm * mm

    buf = io.BytesIO()
    c   = rl_canvas.Canvas(buf, pagesize=(PG_W_pt, PG_H_pt))
    c.setTitle("Kartu Peserta - {}".format(nomor))
    c.drawImage(ImageReader(png_buf), 0, 0,
                width=PG_W_pt, height=PG_H_pt,
                preserveAspectRatio=False)
    c.save()
    buf.seek(0)
    return buf
