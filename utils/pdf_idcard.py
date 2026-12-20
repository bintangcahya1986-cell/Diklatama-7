"""PDF dan PNG Kartu Peserta CBP-KPP DKAC Sugio — B2 portrait (500 x 707 mm).

Ekspor tersedia dalam dua format:
  buat_pdf_idcard(...) -> BytesIO berisi PDF
  buat_png_idcard(...) -> BytesIO berisi PNG (render via Pillow)

Layout (atas ke bawah):
  HEADER  — strip hijau: logo CBP | CBP-KPP/DKAC Sugio/KARTU PESERTA | logo KPP
  DIVIDER — garis emas
  FOTO    — lingkaran diameter 130 mm terpusat, bingkai emas
  NAMA    — nama peserta, font besar, tengah
  JABATAN — jabatan (opsional)
  NOMOR   — nomor peserta
  QR CODE — 170x170 mm, bingkai emas, label
  INFO    — ranting / CBP-KPP DKAC Sugio
  DIVIDER — garis emas
  FOOTER  — strip hijau
"""
import io
import os

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as rl_canvas

from config import Config

# ════════════════════════════════════════════════════════════
#  HALAMAN (mm)
# ════════════════════════════════════════════════════════════
PG_W = 500.0
PG_H = 707.0

# ════════════════════════════════════════════════════════════
#  LAYOUT KONSTANTA (mm kecuali font = pt)
# ════════════════════════════════════════════════════════════
# Header
HDR_H       = 88.0
HDR_LOGO_SZ = 60.0
HDR_LOGO_MG = 18.0
HDR_F_ORG   = 50
HDR_F_SUB   = 30
HDR_F_JDL   = 20

# Divider
DIV_LW = 2.5
DIV_MG = 0.0

# Panel
PNL_L = 18.0
PNL_R = PG_W - 18.0

# Foto lingkaran (diameter = lebar = tinggi)
FOTO_TOP = 100.0
FOTO_D   = 130.0   # diameter lingkaran (mm)
FOTO_BW  = 3.5     # ketebalan bingkai emas (mm)
FOTO_BOT = FOTO_TOP + FOTO_D   # 230 mm

# Nama
NAMA_TOP  = FOTO_BOT + 16.0   # 246 mm
NAMA_F    = 90
NAMA_LINE = 36.0
NAMA_MAXC = 20

# Jabatan
JAB_F  = 50
JAB_SP = 6.0

# Nomor
NOMOR_F  = 44
NOMOR_SP = 8.0

# QR — posisi absolut (mm dari atas)
# Kalkulasi: footer mulai 679 mm; sisakan gap 30 mm + label 20 mm + info 20 mm = 70 mm
# QR_BOT = 679 - 70 = 609; QR_SZ + 2*QR_PAD = 180 mm; QR_TOP = 609 - 180 = 429 mm
QR_SZ      = 170.0
QR_PAD     = 5.0
QR_BW      = 3.5
QR_BINGKAI = QR_SZ + 2 * QR_PAD   # 180 mm
QR_BOT     = 609.0
QR_TOP     = QR_BOT - QR_BINGKAI   # 429 mm

# Label QR
QR_LBL_F  = 26
QR_LBL_MT = 7.0

# Info
INFO_F  = 28
INFO_MT = 6.0

# Footer
FTR_H = 28.0
FTR_F = 18

# ════════════════════════════════════════════════════════════
#  WARNA
# ════════════════════════════════════════════════════════════
C_HIJAU_TUA  = colors.HexColor("#071a0c")
C_HIJAU_ORG  = colors.HexColor("#1b6b2c")
C_EMAS       = colors.HexColor("#d4aa00")
C_PUTIH      = colors.white
C_ABU_MUDA   = colors.HexColor("#eef2ee")
C_ABU        = colors.HexColor("#9eaaa0")
C_TEKS_GELAP = colors.HexColor("#071a0c")
C_TEKS_ABU   = colors.HexColor("#3a3a3a")
C_TEKS_KECIL = colors.HexColor("#555555")
C_HIJAU_TEKS = colors.HexColor("#b8e0bc")

FB = "Helvetica-Bold"
FN = "Helvetica"


# ════════════════════════════════════════════════════════════
#  HELPERS
# ════════════════════════════════════════════════════════════
def pt(x_mm):
    return x_mm * mm


def top(y_mm):
    return pt(PG_H - y_mm)


def _base():
    return os.path.dirname(Config.DATABASE)


def _static(*parts):
    return os.path.join(_base(), "static", *parts)


def _buka_gambar(rel_path):
    if not rel_path:
        return None
    abs_path = _static(rel_path)
    if os.path.isfile(abs_path):
        try:
            return ImageReader(abs_path)
        except Exception:
            return None
    return None


def _logo(nama):
    p = _static("img", nama)
    if os.path.isfile(p):
        try:
            return ImageReader(p)
        except Exception:
            return None
    return None


def _buat_qr_png(token_nilai):
    import qrcode
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=18,
        border=4,
    )
    qr.add_data(token_nilai)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


def _font_otomatis(teks, font_base, max_chars):
    if len(teks) <= max_chars:
        return font_base, [teks]
    kata = teks.split()
    n = len(kata)
    b1 = " ".join(kata[:n // 2])
    b2 = " ".join(kata[n // 2:])
    maks = max(len(b1), len(b2))
    if maks > max_chars:
        font_base = max(int(font_base * max_chars / maks), 36)
    return font_base, [b for b in [b1, b2] if b]


def _kolom(item, nama, default=""):
    keys = item.keys() if hasattr(item, "keys") else []
    v = item[nama] if nama in keys else None
    if v is None or str(v).strip() in ("", "-", "None"):
        return default
    return str(v).strip()


# ════════════════════════════════════════════════════════════
#  PDF
# ════════════════════════════════════════════════════════════
def buat_pdf_idcard(item_anggota, token_nilai, path_foto=None,
                    path_background=None):
    """Membangun PDF Kartu Peserta B2 portrait dan mengembalikan BytesIO."""
    nama_lengkap = _kolom(item_anggota, "nama_lengkap")
    nomor        = _kolom(item_anggota, "nomor_identitas")
    jabatan      = _kolom(item_anggota, "jabatan")
    ranting      = _kolom(item_anggota, "asal_ranting")

    buf = io.BytesIO()
    c   = rl_canvas.Canvas(buf, pagesize=(pt(PG_W), pt(PG_H)))
    c.setTitle("Kartu Peserta - {}".format(nomor))
    cx = pt(PG_W / 2)

    # 0 — BACKGROUND
    bg = _buka_gambar(path_background)
    if bg:
        c.drawImage(bg, 0, 0, width=pt(PG_W), height=pt(PG_H),
                    preserveAspectRatio=False)
    else:
        c.setFillColor(C_HIJAU_TUA)
        c.rect(0, 0, pt(PG_W), pt(PG_H), fill=1, stroke=0)
        c.setFillColorRGB(0.12, 0.44, 0.19, alpha=0.46)
        c.rect(0, pt(PG_H * 0.12), pt(PG_W), pt(PG_H * 0.76), fill=1, stroke=0)

    # 1 — HEADER
    hdr_bot = top(HDR_H)
    c.setFillColorRGB(0.027, 0.10, 0.047, alpha=0.93)
    c.rect(0, hdr_bot, pt(PG_W), pt(HDR_H), fill=1, stroke=0)

    logo_sz = pt(HDR_LOGO_SZ)
    logo_mg = pt(HDR_LOGO_MG)
    logo_y  = hdr_bot + (pt(HDR_H) - logo_sz) / 2
    cbp = _logo("logo_cbp.png")
    kpp = _logo("logo_kpp.png")
    if cbp:
        c.drawImage(cbp, logo_mg, logo_y, width=logo_sz, height=logo_sz,
                    preserveAspectRatio=True, mask="auto")
    if kpp:
        c.drawImage(kpp, pt(PG_W) - logo_mg - logo_sz, logo_y,
                    width=logo_sz, height=logo_sz,
                    preserveAspectRatio=True, mask="auto")

    b_org = hdr_bot + pt(HDR_H) * 0.70
    c.setFillColor(C_PUTIH)
    c.setFont(FB, HDR_F_ORG)
    c.drawCentredString(cx, b_org, "CBP-KPP")
    c.setFont(FN, HDR_F_SUB)
    c.setFillColor(C_HIJAU_TEKS)
    c.drawCentredString(cx, b_org - pt(15), "DKAC Sugio")
    c.setFont(FB, HDR_F_JDL)
    c.setFillColor(C_EMAS)
    c.drawCentredString(cx, b_org - pt(28), "KARTU  PESERTA")

    # 2 — DIVIDER ATAS
    c.setStrokeColor(C_EMAS)
    c.setLineWidth(pt(DIV_LW / mm))
    c.line(pt(DIV_MG), top(HDR_H + 0.5), pt(PG_W - DIV_MG), top(HDR_H + 0.5))

    # 3 — PANEL PUTIH
    c.setFillColorRGB(1, 1, 1, alpha=0.87)
    c.roundRect(pt(PNL_L), top(PG_H - FTR_H - 2),
                pt(PNL_R - PNL_L),
                pt(PG_H - FTR_H - 2 - HDR_H - 1),
                radius=pt(5), fill=1, stroke=0)

    # 4 — FOTO LINGKARAN
    foto_cx = cx
    foto_cy = top(FOTO_TOP + FOTO_D / 2)   # y tengah lingkaran
    radius  = pt(FOTO_D / 2)

    # Clip path lingkaran → foto terpotong menjadi bulat
    c.saveState()
    path = c.beginPath()
    path.circle(foto_cx, foto_cy, radius)
    c.clipPath(path, stroke=0, fill=0)

    foto = _buka_gambar(path_foto)
    foto_x  = pt((PG_W - FOTO_D) / 2)
    foto_yr = top(FOTO_BOT)
    if foto:
        c.drawImage(foto, foto_x, foto_yr,
                    width=pt(FOTO_D), height=pt(FOTO_D),
                    preserveAspectRatio=False)
    else:
        c.setFillColor(C_ABU_MUDA)
        c.circle(foto_cx, foto_cy, radius, fill=1, stroke=0)
        c.setFillColor(C_ABU)
        c.setFont(FB, 28)
        c.drawCentredString(foto_cx, foto_cy + pt(8), "Foto belum")
        c.setFont(FN, 20)
        c.drawCentredString(foto_cx, foto_cy - pt(8), "tersedia")
    c.restoreState()

    # Bingkai emas lingkaran
    c.setStrokeColor(C_EMAS)
    c.setLineWidth(pt(FOTO_BW / mm))
    c.circle(foto_cx, foto_cy, radius, fill=0, stroke=1)

    # 5 — NAMA
    nama_f, baris_nama = _font_otomatis(nama_lengkap, NAMA_F, NAMA_MAXC)
    line_h = nama_f * 0.40
    c.setFont(FB, nama_f)
    c.setFillColor(C_TEKS_GELAP)
    for i, baris in enumerate(baris_nama):
        c.drawCentredString(cx, top(NAMA_TOP + i * line_h), baris)
    kursor = NAMA_TOP + len(baris_nama) * line_h

    # 6 — JABATAN
    if jabatan:
        kursor += JAB_SP
        c.setFont(FN, JAB_F)
        c.setFillColor(C_TEKS_ABU)
        c.drawCentredString(cx, top(kursor + JAB_F * 0.38), jabatan)
        kursor += JAB_F * 0.42

    # 7 — NOMOR
    kursor += NOMOR_SP
    c.setFont(FB, NOMOR_F)
    c.setFillColor(C_HIJAU_ORG)
    c.drawCentredString(cx, top(kursor + NOMOR_F * 0.38), nomor)

    # 8 — QR CODE
    qr_x_rl = pt((PG_W - QR_BINGKAI) / 2)
    qr_y_rl = top(QR_BOT)
    c.setFillColor(C_PUTIH)
    c.setStrokeColor(C_EMAS)
    c.setLineWidth(pt(QR_BW / mm))
    c.roundRect(qr_x_rl, qr_y_rl, pt(QR_BINGKAI), pt(QR_BINGKAI),
                radius=pt(4), fill=1, stroke=1)
    qr_buf = _buat_qr_png(token_nilai)
    c.drawImage(ImageReader(qr_buf),
                qr_x_rl + pt(QR_PAD),
                qr_y_rl + pt(QR_PAD),
                width=pt(QR_SZ), height=pt(QR_SZ))

    # 9 — LABEL QR
    lbl_top = QR_BOT + QR_LBL_MT
    c.setFont(FB, QR_LBL_F)
    c.setFillColor(C_TEKS_KECIL)
    c.drawCentredString(cx, top(lbl_top + QR_LBL_F * 0.38), "SCAN UNTUK PRESENSI")

    # 10 — INFO ORGANISASI
    info_top = lbl_top + QR_LBL_F * 0.42 + INFO_MT
    if ranting:
        c.setFont(FN, INFO_F)
        c.setFillColor(C_TEKS_ABU)
        c.drawCentredString(cx, top(info_top + INFO_F * 0.38), ranting)
        info_top += INFO_F * 0.44 + 4
    c.setFont(FN, INFO_F)
    c.setFillColor(C_TEKS_KECIL)
    c.drawCentredString(cx, top(info_top + INFO_F * 0.38), "CBP-KPP DKAC Sugio")

    # 11 — DIVIDER BAWAH
    c.setStrokeColor(C_EMAS)
    c.setLineWidth(pt(DIV_LW / mm))
    c.line(pt(DIV_MG), top(PG_H - FTR_H - 0.5),
           pt(PG_W - DIV_MG), top(PG_H - FTR_H - 0.5))

    # 12 — FOOTER
    c.setFillColorRGB(0.027, 0.10, 0.047, alpha=0.93)
    c.rect(0, 0, pt(PG_W), pt(FTR_H), fill=1, stroke=0)
    c.setFont(FN, FTR_F)
    c.setFillColor(C_HIJAU_TEKS)
    c.drawCentredString(
        cx, pt(FTR_H / 2 - 3),
        "Kartu ini berlaku selama masa kegiatan berlangsung"
        "  \u2022  CBP-KPP DKAC Sugio")

    c.save()
    buf.seek(0)
    return buf


# ════════════════════════════════════════════════════════════
#  PNG  (render via Pillow — tidak perlu browser/headless)
# ════════════════════════════════════════════════════════════
# Resolusi PNG: 150 dpi untuk pratinjau cepat / 300 dpi untuk cetak.
_PNG_DPI = 150


def _mm_to_px(x_mm, dpi=_PNG_DPI):
    return int(round(x_mm / 25.4 * dpi))


def buat_png_idcard(item_anggota, token_nilai, path_foto=None,
                    path_background=None, dpi=_PNG_DPI):
    """Render Kartu Peserta sebagai PNG via Pillow dan kembalikan BytesIO.

    Proses: buat PDF di memori → konversi halaman pertama ke PNG.
    Membutuhkan pdf2image + poppler, ATAU Pillow saja (via reportlab rasterize).
    Fallback: konversi langsung dengan Pillow draw jika pdf2image tidak tersedia.
    """
    # Coba konversi PDF → PNG via pdf2image (paling akurat)
    try:
        from pdf2image import convert_from_bytes
        pdf_buf = buat_pdf_idcard(item_anggota, token_nilai,
                                   path_foto, path_background)
        pages = convert_from_bytes(pdf_buf.read(), dpi=dpi, first_page=1, last_page=1)
        png_buf = io.BytesIO()
        pages[0].save(png_buf, format="PNG")
        png_buf.seek(0)
        return png_buf
    except Exception:
        pass  # pdf2image tidak tersedia atau poppler belum dipasang

    # Fallback: render langsung dengan Pillow tanpa PDF
    return _render_png_pillow(item_anggota, token_nilai,
                               path_foto, path_background, dpi)


def _render_png_pillow(item_anggota, token_nilai, path_foto=None,
                        path_background=None, dpi=_PNG_DPI):
    """Render Kartu Peserta sebagai PNG murni menggunakan Pillow."""
    from PIL import Image, ImageDraw, ImageFont, ImageOps

    def px(x_mm):
        return _mm_to_px(x_mm, dpi)

    W = px(PG_W)
    H = px(PG_H)

    nama_lengkap = _kolom(item_anggota, "nama_lengkap")
    nomor        = _kolom(item_anggota, "nomor_identitas")
    jabatan      = _kolom(item_anggota, "jabatan")
    ranting      = _kolom(item_anggota, "asal_ranting")

    # ── Kanvas ──────────────────────────────────────────────
    img = Image.new("RGB", (W, H), (7, 26, 12))
    draw = ImageDraw.Draw(img)

    # Gradien hijau sederhana (tiga lapisan)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rectangle([0, px(PG_H * 0.12), W, px(PG_H * 0.88)],
                 fill=(31, 107, 44, 118))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(img)

    # Background gambar (bila ada)
    bg_path = _static(path_background) if path_background else None
    if bg_path and os.path.isfile(bg_path):
        try:
            bg = Image.open(bg_path).convert("RGB").resize((W, H), Image.LANCZOS)
            img.paste(bg, (0, 0))
            draw = ImageDraw.Draw(img)
        except Exception:
            pass

    # ── Font (pakai built-in Pillow bila Helvetica tidak ada) ──
    def _font(bold=False, size_mm=10):
        size_px = px(size_mm)
        try:
            nama = "arialbd.ttf" if bold else "arial.ttf"
            return ImageFont.truetype(nama, size_px)
        except Exception:
            return ImageFont.load_default()

    # ── Header ──────────────────────────────────────────────
    HDR_PX = px(HDR_H)
    draw.rectangle([0, 0, W, HDR_PX], fill=(7, 26, 12, 236))

    # Logo CBP dan KPP
    for logo_nama, x_offset in [("logo_cbp.png", px(HDR_LOGO_MG)),
                                  ("logo_kpp.png", W - px(HDR_LOGO_MG) - px(HDR_LOGO_SZ))]:
        lp = _static("img", logo_nama)
        if os.path.isfile(lp):
            try:
                lg = Image.open(lp).convert("RGBA")
                lg = lg.resize((px(HDR_LOGO_SZ), px(HDR_LOGO_SZ)), Image.LANCZOS)
                ly = (HDR_PX - px(HDR_LOGO_SZ)) // 2
                img.paste(lg, (x_offset, ly), lg)
                draw = ImageDraw.Draw(img)
            except Exception:
                pass

    # Teks header
    fn_org = _font(bold=True, size_mm=18)
    fn_sub = _font(bold=False, size_mm=10)
    fn_jdl = _font(bold=True, size_mm=7)
    _tc = lambda f, t, c, yo: draw.text((W // 2, yo), t, font=f, fill=c,
                                         anchor="mm")
    _tc(fn_org, "CBP-KPP",      (255, 255, 255), int(HDR_PX * 0.40))
    _tc(fn_sub, "DKAC Sugio",   (184, 224, 188), int(HDR_PX * 0.60))
    _tc(fn_jdl, "KARTU PESERTA",(241, 196, 15),  int(HDR_PX * 0.78))

    # ── Divider emas atas ──────────────────────────────────
    draw.line([(0, HDR_PX + px(1)), (W, HDR_PX + px(1))],
              fill=(212, 170, 0), width=px(DIV_LW))

    # ── Panel putih ────────────────────────────────────────
    panel_top = HDR_PX + px(2)
    panel_bot = H - px(FTR_H) - px(2)
    pov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd  = ImageDraw.Draw(pov)
    pd.rectangle([px(PNL_L), panel_top, W - px(PNL_L), panel_bot],
                 fill=(255, 255, 255, 220))
    img = Image.alpha_composite(img.convert("RGBA"), pov).convert("RGB")
    draw = ImageDraw.Draw(img)

    # ── Foto lingkaran ─────────────────────────────────────
    fc_x = W // 2
    fc_y = px(FOTO_TOP + FOTO_D / 2)
    r    = px(FOTO_D / 2)

    # Latar lingkaran
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse([fc_x - r, fc_y - r, fc_x + r, fc_y + r], fill=255)

    foto_abs = _static(path_foto) if path_foto else None
    if foto_abs and os.path.isfile(foto_abs):
        try:
            fo = Image.open(foto_abs).convert("RGB")
            fo = ImageOps.fit(fo, (r * 2, r * 2), Image.LANCZOS)
            temp = Image.new("RGB", (W, H), (238, 242, 238))
            temp.paste(fo, (fc_x - r, fc_y - r))
            img.paste(temp, (0, 0), mask)
            draw = ImageDraw.Draw(img)
        except Exception:
            pass
    else:
        # Placeholder abu-abu
        pla = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(pla).ellipse([fc_x - r, fc_y - r, fc_x + r, fc_y + r],
                                     fill=(238, 242, 238, 240))
        img = Image.alpha_composite(img.convert("RGBA"), pla).convert("RGB")
        draw = ImageDraw.Draw(img)
        fn_ph = _font(bold=True, size_mm=7)
        draw.text((fc_x, fc_y - px(4)), "Foto belum", font=fn_ph,
                  fill=(158, 170, 160), anchor="mm")
        draw.text((fc_x, fc_y + px(6)), "tersedia", font=fn_ph,
                  fill=(158, 170, 160), anchor="mm")

    # Bingkai emas lingkaran
    draw.ellipse([fc_x - r - px(FOTO_BW), fc_y - r - px(FOTO_BW),
                  fc_x + r + px(FOTO_BW), fc_y + r + px(FOTO_BW)],
                 outline=(212, 170, 0), width=px(FOTO_BW))

    # ── Nama ───────────────────────────────────────────────
    nama_f_pt, baris_nama = _font_otomatis(nama_lengkap, 32, NAMA_MAXC)
    fn_nama = _font(bold=True, size_mm=nama_f_pt * 0.35)
    ny = px(NAMA_TOP)
    line_h_px = px(NAMA_LINE * 0.6)
    for baris in baris_nama:
        draw.text((W // 2, ny), baris, font=fn_nama, fill=(7, 26, 12), anchor="mt")
        ny += line_h_px

    if jabatan:
        fn_jab = _font(bold=False, size_mm=8)
        draw.text((W // 2, ny + px(JAB_SP)), jabatan, font=fn_jab,
                  fill=(58, 58, 58), anchor="mt")
        ny += px(JAB_SP) + px(JAB_F * 0.35)

    # ── Nomor ──────────────────────────────────────────────
    fn_nom = _font(bold=True, size_mm=8)
    draw.text((W // 2, ny + px(NOMOR_SP)), nomor, font=fn_nom,
              fill=(27, 107, 44), anchor="mt")

    # ── QR Code ─────────────────────────────────────────────
    import qrcode
    qr_obj = qrcode.QRCode(version=None,
                            error_correction=qrcode.constants.ERROR_CORRECT_H,
                            box_size=10, border=4)
    qr_obj.add_data(token_nilai)
    qr_obj.make(fit=True)
    qr_img = qr_obj.make_image(fill_color="black", back_color="white").convert("RGB")
    qr_px  = px(QR_SZ)
    qr_img = qr_img.resize((qr_px, qr_px), Image.LANCZOS)

    qr_top = px(QR_TOP)
    qr_x0  = (W - px(QR_BINGKAI)) // 2
    # Latar putih bingkai emas
    draw.rounded_rectangle([qr_x0, qr_top,
                             qr_x0 + px(QR_BINGKAI), qr_top + px(QR_BINGKAI)],
                            radius=px(4), fill=(255, 255, 255),
                            outline=(212, 170, 0), width=px(QR_BW))
    img.paste(qr_img, (qr_x0 + px(QR_PAD), qr_top + px(QR_PAD)))
    draw = ImageDraw.Draw(img)

    # Label QR
    fn_lbl = _font(bold=True, size_mm=5)
    lbl_y  = qr_top + px(QR_BINGKAI) + px(QR_LBL_MT)
    draw.text((W // 2, lbl_y), "SCAN UNTUK PRESENSI", font=fn_lbl,
              fill=(85, 85, 85), anchor="mt")

    # ── Info ───────────────────────────────────────────────
    fn_inf  = _font(bold=False, size_mm=5)
    info_y  = lbl_y + px(10) + px(INFO_MT)
    if ranting:
        draw.text((W // 2, info_y), ranting, font=fn_inf, fill=(58, 58, 58), anchor="mt")
        info_y += px(10)
    draw.text((W // 2, info_y), "CBP-KPP DKAC Sugio", font=fn_inf,
              fill=(85, 85, 85), anchor="mt")

    # ── Divider bawah ──────────────────────────────────────
    div_y = H - px(FTR_H) - px(1)
    draw.line([(0, div_y), (W, div_y)], fill=(212, 170, 0), width=px(DIV_LW))

    # ── Footer ─────────────────────────────────────────────
    draw.rectangle([0, H - px(FTR_H), W, H], fill=(7, 26, 12))
    fn_ftr = _font(bold=False, size_mm=4)
    draw.text((W // 2, H - px(FTR_H) // 2),
              "Kartu ini berlaku selama masa kegiatan berlangsung  \u2022  CBP-KPP DKAC Sugio",
              font=fn_ftr, fill=(184, 224, 188), anchor="mm")

    # ── Simpan ─────────────────────────────────────────────
    png_buf = io.BytesIO()
    img.save(png_buf, format="PNG", optimize=True)
    png_buf.seek(0)
    return png_buf
