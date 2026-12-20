"""PDF Kartu Peserta CBP-KPP DKAC Sugio — B2 portrait (500 × 707 mm).

Sistem koordinat:
- Semua ukuran dalam mm di bagian KONSTANTA.
- pt(x) → konversi mm ke points (1 mm = 2.8346 pt).
- top(y_mm) → jarak dari atas (mm) ke koordinat Y reportlab (dari bawah).

Layout (atas→bawah):
  HEADER  ~13%  strip hijau tua: logo CBP | nama org | logo KPP
  DIVIDER       garis emas
  FOTO    ~30%  foto peserta portrait terpusat, bingkai emas
  NAMA    ~12%  nama lengkap (font besar), jabatan
  NOMOR   ~ 6%  nomor peserta
  QR      ~28%  QR Code besar terpusat, bingkai emas
  INFO    ~ 5%  ranting / identitas organisasi
  DIVIDER       garis emas
  FOOTER  ~ 4%  strip hijau tua
"""
import io
import os
import textwrap

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as rl_canvas

from config import Config

# ════════════════════════════════════════════════════════════
#  UKURAN HALAMAN (mm)
# ════════════════════════════════════════════════════════════
PG_W = 500.0
PG_H = 707.0

# ════════════════════════════════════════════════════════════
#  KONSTANTA LAYOUT (semua dalam mm kecuali font dalam pt)
# ════════════════════════════════════════════════════════════

# -- Header --
HDR_H       = 90.0    # tinggi strip header
HDR_LOGO_SZ = 62.0    # sisi logo (bujur sangkar, rasio asli terjaga)
HDR_LOGO_MG = 18.0    # margin kiri/kanan logo
HDR_F_ORG   = 52      # pt "CBP-KPP"
HDR_F_SUB   = 32      # pt "DKAC Sugio"
HDR_F_JDL   = 22      # pt "KARTU PESERTA"

# -- Divider --
DIV_LW = 2.5          # mm ketebalan garis emas
DIV_MG = 0.0          # margin (0 = ujung ke ujung)

# -- Foto --
FOTO_MT  = 22.0       # mm dari divider atas ke foto
FOTO_W   = 160.0      # mm lebar foto (proporsional di B2)
FOTO_H   = 213.0      # mm tinggi foto (rasio 3:4 persis)
FOTO_BW  = 3.5        # mm ketebalan bingkai emas

# -- Nama --
NAMA_MT   = 16.0      # mm dari bawah foto ke baseline nama
NAMA_F    = 100       # pt nama lengkap
JAB_F     = 56        # pt jabatan
NAMA_LINE = 40.0      # mm jarak antar baris jika nama panjang

# -- Nomor --
NOMOR_MT  = 10.0      # mm dari jabatan ke nomor
NOMOR_F   = 48        # pt nomor peserta

# -- QR --
QR_MT     = 18.0      # mm dari nomor ke bingkai QR
QR_SZ     = 210.0     # mm sisi QR (21 cm)
QR_BW     = 4.0       # mm border bingkai emas
QR_PAD    = 6.0       # mm padding putih dalam bingkai
QR_LBL_F  = 28        # pt "SCAN UNTUK PRESENSI"
QR_LBL_MT = 8.0       # mm dari bawah QR ke label

# -- Info bawah --
INFO_MT   = 10.0      # mm dari label QR ke info
INFO_F    = 32        # pt ranting/organisasi

# -- Footer --
FTR_H     = 28.0      # mm tinggi strip footer
FTR_F     = 20        # pt teks footer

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
    """mm → points."""
    return x_mm * mm


def top(y_mm):
    """Jarak dari atas (mm) → koordinat Y reportlab (points dari bawah)."""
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
        box_size=20,
        border=4,
    )
    qr.add_data(token_nilai)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


def _draw_teks_tengah_multiline(c, teks, font, font_size, fill_color,
                                 x_tengah, y_start_top_mm,
                                 max_chars=20, line_h_mm=None):
    """Gambar teks terpusat, multiline bila panjang.

    Mengembalikan y_mm titik terbawah teks (dari atas halaman).
    """
    if line_h_mm is None:
        line_h_mm = font_size * 0.42   # ≈ 1.2× tinggi font dalam mm
    baris = textwrap.wrap(teks, width=max_chars) or [teks]
    baris = baris[:3]  # maks 3 baris
    c.setFont(font, font_size)
    c.setFillColor(fill_color)
    for i, b in enumerate(baris):
        y_pt = top(y_start_top_mm + i * line_h_mm)
        c.drawCentredString(x_tengah, y_pt, b)
    return y_start_top_mm + len(baris) * line_h_mm


# ════════════════════════════════════════════════════════════
#  FUNGSI UTAMA
# ════════════════════════════════════════════════════════════
def buat_pdf_idcard(item_anggota, token_nilai, path_foto=None,
                    path_background=None):
    """Membangun PDF Kartu Peserta B2 portrait dan mengembalikan BytesIO."""
    keys = item_anggota.keys() if hasattr(item_anggota, "keys") else []

    def col(nama, default=""):
        return (item_anggota[nama] if nama in keys else None) or default

    nama_lengkap = col("nama_lengkap")
    nomor        = col("nomor_identitas")
    jabatan      = col("jabatan")
    ranting      = col("asal_ranting")

    buf = io.BytesIO()
    c   = rl_canvas.Canvas(buf, pagesize=(pt(PG_W), pt(PG_H)))
    c.setTitle("Kartu Peserta - {}".format(nomor))

    cx = pt(PG_W / 2)   # x tengah halaman (points)

    # ── 0. BACKGROUND ────────────────────────────────────────
    bg = _buka_gambar(path_background)
    if bg:
        c.drawImage(bg, 0, 0, width=pt(PG_W), height=pt(PG_H),
                    preserveAspectRatio=False)
    else:
        # Latar hijau tua solid + highlight tengah
        c.setFillColor(C_HIJAU_TUA)
        c.rect(0, 0, pt(PG_W), pt(PG_H), fill=1, stroke=0)
        c.setFillColorRGB(0.12, 0.44, 0.19, alpha=0.50)
        c.rect(0, pt(PG_H * 0.12), pt(PG_W), pt(PG_H * 0.76), fill=1, stroke=0)

    # ── 1. HEADER STRIP ──────────────────────────────────────
    hdr_bot = top(HDR_H)
    c.setFillColorRGB(0.027, 0.10, 0.047, alpha=0.92)
    c.rect(0, hdr_bot, pt(PG_W), pt(HDR_H), fill=1, stroke=0)

    logo_sz = pt(HDR_LOGO_SZ)
    logo_mg = pt(HDR_LOGO_MG)
    logo_y  = hdr_bot + (pt(HDR_H) - logo_sz) / 2

    cbp = _logo("logo_cbp.png")
    kpp = _logo("logo_kpp.png")
    if cbp:
        c.drawImage(cbp, logo_mg, logo_y,
                    width=logo_sz, height=logo_sz,
                    preserveAspectRatio=True, mask="auto")
    if kpp:
        c.drawImage(kpp, pt(PG_W) - logo_mg - logo_sz, logo_y,
                    width=logo_sz, height=logo_sz,
                    preserveAspectRatio=True, mask="auto")

    # Teks organisasi (baseline bertingkat dari bawah strip)
    b_org  = hdr_bot + pt(HDR_H) * 0.68
    c.setFillColor(C_PUTIH)
    c.setFont(FB, HDR_F_ORG)
    c.drawCentredString(cx, b_org, "CBP-KPP")
    c.setFont(FN, HDR_F_SUB)
    c.setFillColor(C_HIJAU_TEKS)
    c.drawCentredString(cx, b_org - pt(16), "DKAC Sugio")
    c.setFont(FB, HDR_F_JDL)
    c.setFillColor(C_EMAS)
    c.drawCentredString(cx, b_org - pt(30), "KARTU  PESERTA")

    # ── 2. DIVIDER ATAS ───────────────────────────────────────
    div1_y = top(HDR_H + 1)
    c.setStrokeColor(C_EMAS)
    c.setLineWidth(pt(DIV_LW / mm))
    c.line(pt(DIV_MG), div1_y, pt(PG_W - DIV_MG), div1_y)

    # ── 3. PANEL PUTIH (konten utama) ─────────────────────────
    PNL_T = HDR_H + 2
    PNL_B = PG_H - FTR_H - 2
    PNL_H = PNL_B - PNL_T
    PNL_L, PNL_R = 15.0, PG_W - 15.0

    c.setFillColorRGB(1, 1, 1, alpha=0.88)
    c.roundRect(pt(PNL_L), top(PNL_B),
                pt(PNL_R - PNL_L), pt(PNL_H),
                radius=pt(5), fill=1, stroke=0)

    # ── 4. FOTO PESERTA ───────────────────────────────────────
    FOTO_Y_TOP = PNL_T + FOTO_MT
    FOTO_Y_BOT = FOTO_Y_TOP + FOTO_H

    foto_x  = pt((PG_W - FOTO_W) / 2)
    foto_yr = top(FOTO_Y_BOT)   # bottom-left RL

    # Latar bingkai
    c.setFillColor(C_ABU_MUDA)
    c.setStrokeColor(C_EMAS)
    c.setLineWidth(pt(FOTO_BW / mm))
    c.rect(foto_x, foto_yr, pt(FOTO_W), pt(FOTO_H), fill=1, stroke=1)

    foto = _buka_gambar(path_foto)
    if foto:
        c.drawImage(foto, foto_x, foto_yr,
                    width=pt(FOTO_W), height=pt(FOTO_H),
                    preserveAspectRatio=False)
    else:
        # Pemberitahuan "Foto belum tersedia"
        c.setFillColor(C_ABU)
        c.setFont(FB, 36)
        c.drawCentredString(cx, foto_yr + pt(FOTO_H) / 2 + pt(8),
                            "Foto belum tersedia")
        c.setFont(FN, 24)
        c.drawCentredString(cx, foto_yr + pt(FOTO_H) / 2 - pt(8),
                            "Unggah foto melalui halaman data peserta")

    # ── 5. NAMA PESERTA ───────────────────────────────────────
    # Nama mulai NAMA_MT mm di bawah foto, font besar, tengah
    nama_y0 = FOTO_Y_BOT + NAMA_MT
    nama_y_bawah = _draw_teks_tengah_multiline(
        c, nama_lengkap, FB, NAMA_F, C_TEKS_GELAP, cx,
        nama_y0, max_chars=18, line_h_mm=NAMA_LINE)

    # Jabatan (bila ada)
    if jabatan:
        jab_y0 = nama_y_bawah + 6
        jab_y_bawah = _draw_teks_tengah_multiline(
            c, jabatan, FN, JAB_F, C_TEKS_ABU, cx,
            jab_y0, max_chars=28, line_h_mm=JAB_F * 0.42)
    else:
        jab_y_bawah = nama_y_bawah

    # ── 6. NOMOR PESERTA ──────────────────────────────────────
    nomor_y0 = jab_y_bawah + NOMOR_MT
    c.setFont(FB, NOMOR_F)
    c.setFillColor(C_HIJAU_ORG)
    c.drawCentredString(cx, top(nomor_y0 + NOMOR_F * 0.38), nomor)
    nomor_y_bawah = nomor_y0 + NOMOR_F * 0.42

    # ── 7. QR CODE ────────────────────────────────────────────
    qr_bingkai_sz = QR_SZ + 2 * QR_PAD   # sisi bingkai luar (mm)
    qr_y_top      = nomor_y_bawah + QR_MT

    qr_x_rl = pt((PG_W - qr_bingkai_sz) / 2)
    qr_y_rl = top(qr_y_top + qr_bingkai_sz)

    # Latar putih + bingkai emas
    c.setFillColor(C_PUTIH)
    c.setStrokeColor(C_EMAS)
    c.setLineWidth(pt(QR_BW / mm))
    c.roundRect(qr_x_rl, qr_y_rl,
                pt(qr_bingkai_sz), pt(qr_bingkai_sz),
                radius=pt(4), fill=1, stroke=1)

    qr_buf = _buat_qr_png(token_nilai)
    c.drawImage(ImageReader(qr_buf),
                qr_x_rl + pt(QR_PAD),
                qr_y_rl + pt(QR_PAD),
                width=pt(QR_SZ), height=pt(QR_SZ))

    # Label QR
    lbl_y0 = qr_y_top + qr_bingkai_sz + QR_LBL_MT
    c.setFont(FB, QR_LBL_F)
    c.setFillColor(C_TEKS_KECIL)
    c.drawCentredString(cx, top(lbl_y0 + QR_LBL_F * 0.38),
                        "SCAN UNTUK PRESENSI")
    info_y0 = lbl_y0 + QR_LBL_F * 0.42

    # ── 8. INFO ORGANISASI ────────────────────────────────────
    info_y0 += INFO_MT
    if ranting:
        c.setFont(FN, INFO_F)
        c.setFillColor(C_TEKS_ABU)
        c.drawCentredString(cx, top(info_y0 + INFO_F * 0.38), ranting)
        info_y0 += INFO_F * 0.46

    c.setFont(FN, INFO_F)
    c.setFillColor(C_TEKS_KECIL)
    c.drawCentredString(cx, top(info_y0 + INFO_F * 0.38), "CBP-KPP DKAC Sugio")

    # ── 9. DIVIDER BAWAH ──────────────────────────────────────
    div2_y = top(PG_H - FTR_H - 1)
    c.setStrokeColor(C_EMAS)
    c.setLineWidth(pt(DIV_LW / mm))
    c.line(pt(DIV_MG), div2_y, pt(PG_W - DIV_MG), div2_y)

    # ── 10. FOOTER ────────────────────────────────────────────
    c.setFillColorRGB(0.027, 0.10, 0.047, alpha=0.92)
    c.rect(0, 0, pt(PG_W), pt(FTR_H), fill=1, stroke=0)
    c.setFont(FN, FTR_F)
    c.setFillColor(C_HIJAU_TEKS)
    c.drawCentredString(
        cx, pt(FTR_H / 2 - 3),
        "Kartu ini berlaku selama masa kegiatan berlangsung  \u2022  CBP-KPP DKAC Sugio")

    c.save()
    buf.seek(0)
    return buf
