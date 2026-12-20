"""Pembuatan PDF ID Card B2 portrait (500 × 707 mm) dengan reportlab.

Sistem koordinat yang digunakan:
- Semua ukuran didefinisikan dalam mm di bagian KONSTANTA.
- Konversi ke points (unit internal reportlab) hanya di satu titik: `pt(x)`.
- Koordinat Y reportlab dimulai dari BAWAH halaman (0 = bawah).
  Fungsi pembantu `top(y_mm)` mengonversi "jarak dari atas (mm)" ke points.

Layout vertikal dari atas ke bawah:
  [HEADER 10%]  — strip hijau: logo CBP · nama org · logo KPP
  [DIVIDER]     — garis emas 1 mm
  [FOTO  18%]   — foto peserta 3:4 terpusat, bingkai emas
  [NAMA  10%]   — nama lengkap + jabatan terpusat
  [NOMOR  5%]   — nomor anggota terpusat
  [QR    35%]   — QR Code besar terpusat, bingkai emas, label "Scan"
  [INFO   8%]   — ranting + identitas organisasi
  [DIVIDER]     — garis emas 1 mm
  [FOOTER 4%]   — strip hijau: teks berlaku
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
#  KONSTANTA — semua ukuran dalam mm
# ════════════════════════════════════════════════════════════
# Halaman B2 portrait
PG_W = 500.0   # mm lebar
PG_H = 707.0   # mm tinggi

# Header
HDR_H       = 72.0   # mm tinggi strip header
HDR_LOGO_SZ = 48.0   # mm sisi logo (bujur sangkar)
HDR_LOGO_MG = 16.0   # mm margin kiri/kanan logo
HDR_FONT_ORG  = 32   # pt nama "CBP-KPP"
HDR_FONT_SUB  = 18   # pt "DKAC Sugio"
HDR_FONT_JDL  = 14   # pt "KARTU ANGGOTA"

# Divider (garis emas)
DIV_LW       = 2.0   # mm ketebalan garis
DIV_MG       = 24.0  # mm margin kiri/kanan

# Foto
FOTO_W       = 90.0   # mm lebar foto (proporsional di B2: ~18% lebar)
FOTO_H       = 120.0  # mm tinggi foto (rasio 3:4 persis: 90×120)
FOTO_MT      = 18.0   # mm margin atas dari divider ke foto
FOTO_BW      = 2.5   # mm border width bingkai

# Nama
NAMA_MT      = 12.0  # mm margin atas dari bawah foto ke nama
NAMA_FONT    = 38    # pt nama lengkap
JABATAN_FONT = 24    # pt jabatan
NAMA_LINE_H  = 14.0  # mm jarak antar baris nama jika panjang

# Nomor anggota
NOMOR_MT     = 8.0   # mm margin atas dari jabatan ke nomor
NOMOR_FONT   = 30    # pt nomor "CBP-001"

# QR Code
QR_MT        = 16.0  # mm margin atas dari nomor ke QR
QR_SZ        = 200.0 # mm sisi QR (10×10 cm sangat besar, 20×20 cm lebih proporsional)
QR_BW        = 3.0   # mm border width bingkai QR
QR_PAD       = 4.0   # mm padding dalam bingkai
QR_LBL_FONT  = 16   # pt "Scan untuk presensi"
QR_LBL_MT   = 6.0   # mm margin dari bawah QR ke label

# Info bawah
INFO_MT      = 12.0  # mm dari label QR ke info
INFO_ORG_FONT = 20   # pt nama organisasi
INFO_RNT_FONT = 18   # pt ranting

# Footer
FTR_H        = 20.0  # mm tinggi strip footer
FTR_FONT     = 12    # pt teks footer

# ── Palet ────────────────────────────────────────────────
C_HIJAU_TUA  = colors.HexColor("#0a2a10")
C_HIJAU_ORG  = colors.HexColor("#1b6b2c")
C_EMAS       = colors.HexColor("#d4aa00")
C_PUTIH      = colors.white
C_ABU_MUDA   = colors.HexColor("#f4f6f4")
C_ABU        = colors.HexColor("#b0bac5")
C_TEKS_GELAP = colors.HexColor("#0a2a10")
C_TEKS_ABU   = colors.HexColor("#444444")
C_TEKS_KECIL = colors.HexColor("#666666")
C_HIJAU_TEKS = colors.HexColor("#b8e0bc")

# ── Font built-in reportlab ───────────────────────────────
FB = "Helvetica-Bold"
FN = "Helvetica"


# ════════════════════════════════════════════════════════════
#  PEMBANTU UNIT
# ════════════════════════════════════════════════════════════
def pt(x_mm):
    """Konversi mm → points (unit internal reportlab)."""
    return x_mm * mm


def top(y_mm):
    """Konversi jarak dari atas (mm) → koordinat Y reportlab (points dari bawah)."""
    return pt(PG_H - y_mm)


# ════════════════════════════════════════════════════════════
#  PATH HELPER
# ════════════════════════════════════════════════════════════
def _base():
    """Folder akar proyek."""
    return os.path.dirname(Config.DATABASE)


def _static(*bagian):
    """Path absolut di dalam static/."""
    return os.path.join(_base(), "static", *bagian)


def _buka_gambar(path_relatif_dari_static):
    """ImageReader dari path relatif static/ atau None bila tidak ada."""
    if not path_relatif_dari_static:
        return None
    abs_path = _static(path_relatif_dari_static)
    if os.path.isfile(abs_path):
        try:
            return ImageReader(abs_path)
        except Exception:
            return None
    return None


def _logo(nama_file):
    """ImageReader logo dari static/img/ atau None."""
    p = _static("img", nama_file)
    if os.path.isfile(p):
        try:
            return ImageReader(p)
        except Exception:
            return None
    return None


def _buat_qr_png(token_nilai):
    """PNG QR Code (256×256) dari token; mengembalikan BytesIO."""
    import qrcode
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    qr.add_data(token_nilai)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


# ════════════════════════════════════════════════════════════
#  FUNGSI UTAMA
# ════════════════════════════════════════════════════════════
def buat_pdf_idcard(item_anggota, token_nilai, path_foto=None,
                    path_background=None):
    """Membangun PDF ID Card B2 portrait dan mengembalikannya sebagai BytesIO.

    Parameters
    ----------
    item_anggota     : sqlite3.Row  — baris tabel anggota
    token_nilai      : str          — token QR aktif (tidak diperbarui)
    path_foto        : str | None   — path relatif foto dari static/
    path_background  : str | None   — path relatif background dari static/
    """
    keys = item_anggota.keys() if hasattr(item_anggota, "keys") else []

    def col(nama, default=""):
        return (item_anggota[nama] if nama in keys else None) or default

    nama_lengkap  = col("nama_lengkap")
    nomor         = col("nomor_identitas")
    jabatan       = col("jabatan")
    ranting       = col("asal_ranting")

    buf = io.BytesIO()
    c = rl_canvas.Canvas(buf, pagesize=(pt(PG_W), pt(PG_H)))
    c.setTitle("ID Card - {}".format(nomor))

    tengah = pt(PG_W / 2)   # x tengah dalam points

    # ══ 0. BACKGROUND ══════════════════════════════════════
    bg = _buka_gambar(path_background)
    if bg:
        c.drawImage(bg, 0, 0, width=pt(PG_W), height=pt(PG_H),
                    preserveAspectRatio=False)
    else:
        # Gradien manual: tiga lapisan warna hijau
        c.setFillColor(C_HIJAU_TUA)
        c.rect(0, 0, pt(PG_W), pt(PG_H), fill=1, stroke=0)
        c.setFillColorRGB(0.106, 0.42, 0.173, alpha=0.55)
        c.rect(0, pt(PG_H * 0.15), pt(PG_W), pt(PG_H * 0.70), fill=1, stroke=0)
        c.setFillColorRGB(0.2, 0.55, 0.22, alpha=0.18)
        c.rect(pt(PG_W * 0.1), pt(PG_H * 0.1), pt(PG_W * 0.8),
               pt(PG_H * 0.8), fill=1, stroke=0)

    # ══ 1. HEADER STRIP ════════════════════════════════════
    # Strip gelap setinggi HDR_H mm dari atas
    hdr_y_bot = top(HDR_H)   # Y bawah strip (points)
    c.setFillColorRGB(0.025, 0.1, 0.04, alpha=0.90)
    c.rect(0, hdr_y_bot, pt(PG_W), pt(HDR_H), fill=1, stroke=0)

    # Logo CBP (kiri)
    logo_cbp = _logo("logo_cbp.png")
    logo_kpp = _logo("logo_kpp.png")
    logo_sz   = pt(HDR_LOGO_SZ)
    logo_mg   = pt(HDR_LOGO_MG)
    # Vertikal-tengah logo dalam header
    logo_y = hdr_y_bot + (pt(HDR_H) - logo_sz) / 2

    if logo_cbp:
        c.drawImage(logo_cbp, logo_mg, logo_y,
                    width=logo_sz, height=logo_sz,
                    preserveAspectRatio=True, mask="auto")
    if logo_kpp:
        c.drawImage(logo_kpp, pt(PG_W) - logo_mg - logo_sz, logo_y,
                    width=logo_sz, height=logo_sz,
                    preserveAspectRatio=True, mask="auto")

    # Teks organisasi (tengah header, dari bawah ke atas)
    # Baseline "CBP-KPP" = 72% dari bawah strip
    base_teks = hdr_y_bot + pt(HDR_H) * 0.72
    c.setFillColor(C_PUTIH)
    c.setFont(FB, HDR_FONT_ORG)
    c.drawCentredString(tengah, base_teks, "CBP-KPP")
    c.setFont(FN, HDR_FONT_SUB)
    c.setFillColor(C_HIJAU_TEKS)
    c.drawCentredString(tengah, base_teks - pt(7), "DKAC Sugio")
    c.setFont(FB, HDR_FONT_JDL)
    c.setFillColor(C_EMAS)
    c.drawCentredString(tengah, base_teks - pt(14), "KARTU  PESERTA")

    # ══ 2. DIVIDER ATAS ═════════════════════════════════════
    div1_y = top(HDR_H + 1)
    c.setStrokeColor(C_EMAS)
    c.setLineWidth(pt(DIV_LW / mm))   # konversi mm ke pt agar setLineWidth menerima pt
    c.line(pt(DIV_MG), div1_y, pt(PG_W - DIV_MG), div1_y)

    # ══ 3. PANEL KONTEN (kotak putih semi-transparan) ═══════
    PNL_T = HDR_H + 2         # mm dari atas
    PNL_B = PG_H - FTR_H - 2  # mm dari atas
    PNL_H = PNL_B - PNL_T
    PNL_L = 20.0
    PNL_R = PG_W - 20.0
    PNL_W = PNL_R - PNL_L

    c.setFillColorRGB(1, 1, 1, alpha=0.86)
    c.roundRect(pt(PNL_L), top(PNL_B),
                pt(PNL_W), pt(PNL_H),
                radius=pt(5), fill=1, stroke=0)

    # ══ 4. FOTO PESERTA ═════════════════════════════════════
    # Posisi vertikal foto: PNL_T + FOTO_MT
    FOTO_Y_TOP = PNL_T + FOTO_MT    # mm dari atas halaman, titik atas foto
    FOTO_Y_BOT = FOTO_Y_TOP + FOTO_H

    foto_x = pt((PG_W - FOTO_W) / 2)
    foto_y_rl = top(FOTO_Y_BOT)     # bottom-left dalam koordinat RL

    # Bingkai emas
    c.setStrokeColor(C_EMAS)
    c.setLineWidth(pt(FOTO_BW / mm))
    c.setFillColor(C_ABU_MUDA)
    c.rect(foto_x, foto_y_rl, pt(FOTO_W), pt(FOTO_H), fill=1, stroke=1)

    foto_reader = _buka_gambar(path_foto)
    if foto_reader:
        # Gambar foto dalam kotak yang sudah dibuat (preserveAspectRatio=False
        # → isi penuh bingkai; foto sudah di-crop 3:4 oleh fitur crop di form)
        c.drawImage(foto_reader, foto_x, foto_y_rl,
                    width=pt(FOTO_W), height=pt(FOTO_H),
                    preserveAspectRatio=False)
    else:
        # Pemberitahuan "Foto belum tersedia" — bukan logo
        c.setFillColor(C_ABU_MUDA)
        c.rect(foto_x, foto_y_rl, pt(FOTO_W), pt(FOTO_H), fill=1, stroke=0)
        c.setFillColor(C_ABU)
        c.setFont(FB, 14)
        c.drawCentredString(
            tengah,
            foto_y_rl + pt(FOTO_H) / 2 + pt(4),
            "Foto")
        c.setFont(FN, 12)
        c.drawCentredString(
            tengah,
            foto_y_rl + pt(FOTO_H) / 2 - pt(4),
            "belum tersedia")

    # ══ 5. NAMA LENGKAP ═════════════════════════════════════
    nama_y_top = FOTO_Y_BOT + NAMA_MT   # mm dari atas
    c.setFillColor(C_TEKS_GELAP)
    c.setFont(FB, NAMA_FONT)

    # Bungkus nama bila terlalu panjang (maks 22 karakter per baris)
    baris_nama = textwrap.wrap(nama_lengkap, width=22) or [nama_lengkap]
    # Gambar baris pertama dan kedua (jika ada)
    for i, baris in enumerate(baris_nama[:2]):
        y_baris = top(nama_y_top + i * NAMA_LINE_H)
        c.drawCentredString(tengah, y_baris, baris)

    jml_baris_nama = min(len(baris_nama), 2)
    jabatan_y_top = nama_y_top + jml_baris_nama * NAMA_LINE_H + 4

    if jabatan:
        c.setFont(FN, JABATAN_FONT)
        c.setFillColor(C_TEKS_ABU)
        c.drawCentredString(tengah, top(jabatan_y_top + 2), jabatan)
        nomor_y_top = jabatan_y_top + 12
    else:
        nomor_y_top = jabatan_y_top

    # ══ 6. NOMOR ANGGOTA ════════════════════════════════════
    nomor_y_top += NOMOR_MT
    c.setFont(FB, NOMOR_FONT)
    c.setFillColor(C_HIJAU_ORG)
    c.drawCentredString(tengah, top(nomor_y_top + 8), nomor)

    # ══ 7. QR CODE ══════════════════════════════════════════
    qr_y_top = nomor_y_top + 10 + QR_MT    # mm dari atas (titik atas bingkai QR)
    qr_total  = QR_SZ + 2 * QR_PAD         # sisi bingkai luar (mm)

    # Latar putih + bingkai emas QR
    qr_x_rl = pt((PG_W - qr_total) / 2)
    qr_y_rl = top(qr_y_top + qr_total)

    c.setFillColor(C_PUTIH)
    c.setStrokeColor(C_EMAS)
    c.setLineWidth(pt(QR_BW / mm))
    c.roundRect(qr_x_rl, qr_y_rl, pt(qr_total), pt(qr_total),
                radius=pt(3), fill=1, stroke=1)

    # Gambar QR di dalam padding
    qr_buf = _buat_qr_png(token_nilai)
    c.drawImage(ImageReader(qr_buf),
                qr_x_rl + pt(QR_PAD),
                qr_y_rl + pt(QR_PAD),
                width=pt(QR_SZ), height=pt(QR_SZ))

    # Label "Scan untuk presensi"
    lbl_y_top = qr_y_top + qr_total + QR_LBL_MT
    c.setFont(FN, QR_LBL_FONT)
    c.setFillColor(C_TEKS_KECIL)
    c.drawCentredString(tengah, top(lbl_y_top + 5), "Scan untuk presensi")

    # ══ 8. INFO ORGANISASI ══════════════════════════════════
    info_y_top = lbl_y_top + 8 + INFO_MT

    if ranting:
        c.setFont(FN, INFO_RNT_FONT)
        c.setFillColor(C_TEKS_ABU)
        c.drawCentredString(tengah, top(info_y_top + 5), ranting)
        info_y_top += 11

    c.setFont(FN, INFO_ORG_FONT)
    c.setFillColor(C_TEKS_KECIL)
    c.drawCentredString(tengah, top(info_y_top + 5), "CBP-KPP DKAC Sugio")

    # ══ 9. DIVIDER BAWAH ════════════════════════════════════
    div2_y = top(PG_H - FTR_H - 1)
    c.setStrokeColor(C_EMAS)
    c.setLineWidth(pt(DIV_LW / mm))
    c.line(pt(DIV_MG), div2_y, pt(PG_W - DIV_MG), div2_y)

    # ══ 10. FOOTER STRIP ════════════════════════════════════
    c.setFillColorRGB(0.025, 0.1, 0.04, alpha=0.90)
    c.rect(0, 0, pt(PG_W), pt(FTR_H), fill=1, stroke=0)
    c.setFont(FN, FTR_FONT)
    c.setFillColor(C_HIJAU_TEKS)
    c.drawCentredString(
        tengah, pt(FTR_H / 2 - 2),
                "Kartu ini berlaku selama masa kegiatan berlangsung  \u2022  CBP-KPP DKAC Sugio")

    c.save()
    buf.seek(0)
    return buf
