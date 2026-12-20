"""Utilitas pembuatan PDF ID Card B2 portrait (500 × 707 mm) dengan reportlab.

Desain sepenuhnya dibangun via Python — tidak bergantung browser/headless Chrome.
Elemen yang disertakan (atas→bawah):
  1. Header: logo CBP (kiri) · nama org (tengah) · logo KPP (kanan)
  2. Garis emas
  3. Foto peserta 3×4 cm (rasio wajib)
  4. Nama lengkap + jabatan
  5. QR Code 10×10 cm (dipindai pada cetak fisik)
  6. Nomor anggota + ranting + nama org
  7. Garis emas
  8. Footer
"""
import io
import os

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as rl_canvas

from config import Config

# ── Ukuran halaman B2 portrait ─────────────────────────────
PAGE_W = 500 * mm
PAGE_H = 707 * mm

# ── Palet warna ────────────────────────────────────────────
HIJAU_TUA   = colors.HexColor("#0a2a10")
HIJAU_ORG   = colors.HexColor("#1b6b2c")
EMAS        = colors.HexColor("#d4aa00")
PUTIH       = colors.white
ABU_MUDA    = colors.HexColor("#f1f3f6")
TEKS_GELAP  = colors.HexColor("#0a2a10")
TEKS_ABU    = colors.HexColor("#444444")
TEKS_KECIL  = colors.HexColor("#666666")

# ── Font (Helvetica tersedia built-in di reportlab) ────────
FONT_BOLD    = "Helvetica-Bold"
FONT_NORMAL  = "Helvetica"


def _coba_buka_gambar(path_relatif):
    """Membuka gambar dari path relatif terhadap folder static.

    Mengembalikan ImageReader atau None bila file tidak ada.
    """
    if not path_relatif:
        return None
    path_absolut = os.path.join(
        os.path.dirname(Config.DATABASE), "static", path_relatif)
    if os.path.isfile(path_absolut):
        try:
            return ImageReader(path_absolut)
        except Exception:
            return None
    return None


def _logo_path(nama_file):
    """Path absolut ke file logo di static/img/."""
    return os.path.join(os.path.dirname(Config.DATABASE), "static", "img", nama_file)


def _qr_gambar(token_nilai):
    """Membuat gambar PNG QR Code dari string token; mengembalikan BytesIO."""
    import qrcode
    img = qrcode.make(token_nilai)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


def buat_pdf_idcard(item_anggota, token_nilai, path_foto=None,
                    path_background=None):
    """Membangun PDF ID Card B2 dan mengembalikannya sebagai BytesIO.

    Parameters
    ----------
    item_anggota : sqlite3.Row
        Baris data anggota dari tabel anggota.
    token_nilai  : str
        Nilai token QR aktif anggota (tidak diperbarui di sini).
    path_foto    : str | None
        Path relatif foto dari static/ (mis. 'uploads/foto/foto_xxx.jpg').
    path_background : str | None
        Path relatif background dari static/ (mis. 'uploads/background/bg.jpg').
    """
    buf = io.BytesIO()
    c = rl_canvas.Canvas(buf, pagesize=(PAGE_W, PAGE_H))
    c.setTitle("ID Card - {}".format(item_anggota["nomor_identitas"]))

    # Koordinat Y di reportlab dimulai dari BAWAH; kita konversi dari atas.
    def y(dari_atas_mm):
        return PAGE_H - dari_atas_mm * mm

    # ── 0. Background ──────────────────────────────────────
    bg_img = _coba_buka_gambar(path_background)
    if bg_img:
        c.drawImage(bg_img, 0, 0, width=PAGE_W, height=PAGE_H,
                    preserveAspectRatio=False)
    else:
        # Gradien simulasi: lapisan hijau gelap penuh
        c.setFillColor(HIJAU_TUA)
        c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
        # Overlay hijau org di tengah (efek gradien sederhana)
        c.setFillColorRGB(0.106, 0.42, 0.173, alpha=0.65)
        c.rect(0, PAGE_H * 0.2, PAGE_W, PAGE_H * 0.6, fill=1, stroke=0)

    # ── 1. Header strip hijau gelap ────────────────────────
    HEADER_H = 70 * mm
    c.setFillColor(HIJAU_TUA)
    c.setFillColorRGB(0.04, 0.165, 0.063, alpha=0.85)
    c.rect(0, y(HEADER_H), PAGE_W, HEADER_H, fill=1, stroke=0)

    # Logo CBP (kiri)
    logo_cbp = _logo_path("logo_cbp.png")
    logo_kpp = _logo_path("logo_kpp.png")
    LOGO_SIZE = 42 * mm
    LOGO_MARGIN = 14 * mm
    LOGO_Y = y(HEADER_H) + (HEADER_H - LOGO_SIZE) / 2

    if os.path.isfile(logo_cbp):
        c.drawImage(ImageReader(logo_cbp), LOGO_MARGIN, LOGO_Y,
                    width=LOGO_SIZE, height=LOGO_SIZE,
                    preserveAspectRatio=True, mask="auto")
    if os.path.isfile(logo_kpp):
        c.drawImage(ImageReader(logo_kpp),
                    PAGE_W - LOGO_MARGIN - LOGO_SIZE, LOGO_Y,
                    width=LOGO_SIZE, height=LOGO_SIZE,
                    preserveAspectRatio=True, mask="auto")

    # Teks organisasi (tengah header)
    tengah = PAGE_W / 2
    teks_y = y(HEADER_H) + HEADER_H * 0.72
    c.setFillColor(PUTIH)
    c.setFont(FONT_BOLD, 28)
    c.drawCentredString(tengah, teks_y, "CBP-KPP")
    c.setFont(FONT_NORMAL, 16)
    c.setFillColor(colors.HexColor("#b8e0bc"))
    c.drawCentredString(tengah, teks_y - 20, "DKAC Sugio")
    c.setFont(FONT_BOLD, 12)
    c.setFillColor(EMAS)
    c.drawCentredString(tengah, teks_y - 38, "KARTU  ANGGOTA")

    # ── 2. Garis emas atas ────────────────────────────────
    GARIS_Y_ATAS = HEADER_H + 1
    c.setStrokeColor(EMAS)
    c.setLineWidth(3)
    c.line(20 * mm, y(GARIS_Y_ATAS), PAGE_W - 20 * mm, y(GARIS_Y_ATAS))

    # ── 3. Panel putih semi-transparan untuk konten utama ─
    PANEL_TOP  = GARIS_Y_ATAS + 2
    PANEL_BOT  = 695
    PANEL_L    = 30 * mm
    PANEL_R    = PAGE_W - 30 * mm
    PANEL_W    = PANEL_R - PANEL_L
    c.setFillColorRGB(1, 1, 1, alpha=0.88)
    c.roundRect(PANEL_L, y(PANEL_BOT),
                PANEL_W, (PANEL_BOT - PANEL_TOP) * mm,
                radius=4 * mm, fill=1, stroke=0)

    # ── 4. Foto peserta 3×4 cm (30×40 mm) ────────────────
    FOTO_W = 30 * mm
    FOTO_H = 40 * mm
    FOTO_X = (PAGE_W - FOTO_W) / 2
    FOTO_Y_ATAS = PANEL_TOP + 10
    FOTO_Y_RL   = y(FOTO_Y_ATAS + 40 + 10)   # bottom-left corner ReportLab

    # Bingkai foto
    c.setStrokeColor(EMAS)
    c.setLineWidth(2)
    c.rect(FOTO_X, FOTO_Y_RL, FOTO_W, FOTO_H, fill=0, stroke=1)

    foto_img = _coba_buka_gambar(path_foto)
    if foto_img:
        c.drawImage(foto_img, FOTO_X, FOTO_Y_RL,
                    width=FOTO_W, height=FOTO_H,
                    preserveAspectRatio=False)
    else:
        # Placeholder abu-abu
        c.setFillColor(ABU_MUDA)
        c.rect(FOTO_X, FOTO_Y_RL, FOTO_W, FOTO_H, fill=1, stroke=0)
        c.setFillColor(colors.HexColor("#b0bac5"))
        c.setFont(FONT_BOLD, 32)
        c.drawCentredString(PAGE_W / 2, FOTO_Y_RL + FOTO_H / 2 - 12, "?")

    NAMA_Y_ATAS = FOTO_Y_ATAS + 40 + 12   # mm dari atas, di bawah foto

    # ── 5. Nama peserta ──────────────────────────────────
    c.setFillColor(TEKS_GELAP)
    c.setFont(FONT_BOLD, 22)
    nama = item_anggota["nama_lengkap"] or ""
    c.drawCentredString(PAGE_W / 2, y(NAMA_Y_ATAS + 8), nama)

    jabatan = (item_anggota["jabatan"] if "jabatan" in item_anggota.keys() else None) or ""
    if jabatan:
        c.setFont(FONT_NORMAL, 16)
        c.setFillColor(TEKS_ABU)
        c.drawCentredString(PAGE_W / 2, y(NAMA_Y_ATAS + 18), jabatan)
        QR_Y_ATAS = NAMA_Y_ATAS + 26
    else:
        QR_Y_ATAS = NAMA_Y_ATAS + 16

    # ── 6. QR Code 10×10 cm (100 mm) ─────────────────────
    QR_SIZE = 100 * mm
    QR_X    = (PAGE_W - QR_SIZE) / 2

    # Bingkai emas QR
    c.setStrokeColor(EMAS)
    c.setLineWidth(3)
    c.roundRect(QR_X - 2 * mm, y(QR_Y_ATAS + 100 + 4 + 2),
                QR_SIZE + 4 * mm, QR_SIZE + 4 * mm,
                radius=3 * mm, fill=0, stroke=1)

    # Latar putih di dalam bingkai
    c.setFillColor(PUTIH)
    c.roundRect(QR_X - 2 * mm, y(QR_Y_ATAS + 100 + 4 + 2),
                QR_SIZE + 4 * mm, QR_SIZE + 4 * mm,
                radius=3 * mm, fill=1, stroke=0)

    qr_buf = _qr_gambar(token_nilai)
    c.drawImage(ImageReader(qr_buf), QR_X, y(QR_Y_ATAS + 100 + 4),
                width=QR_SIZE, height=QR_SIZE)

    c.setFont(FONT_NORMAL, 12)
    c.setFillColor(TEKS_KECIL)
    c.drawCentredString(PAGE_W / 2, y(QR_Y_ATAS + 100 + 4 + 8),
                        "Scan untuk presensi")

    # ── 7. Info anggota ──────────────────────────────────
    INFO_Y = QR_Y_ATAS + 100 + 4 + 15

    c.setFont(FONT_BOLD, 20)
    c.setFillColor(HIJAU_ORG)
    nomor = item_anggota["nomor_identitas"] or ""
    c.drawCentredString(PAGE_W / 2, y(INFO_Y + 10), nomor)

    ranting = (item_anggota["asal_ranting"] if "asal_ranting" in item_anggota.keys() else None) or ""
    if ranting:
        c.setFont(FONT_NORMAL, 15)
        c.setFillColor(TEKS_ABU)
        c.drawCentredString(PAGE_W / 2, y(INFO_Y + 22), ranting)

    c.setFont(FONT_NORMAL, 14)
    c.setFillColor(TEKS_KECIL)
    c.drawCentredString(PAGE_W / 2, y(INFO_Y + 32), "CBP-KPP DKAC Sugio")

    # ── 8. Garis emas bawah + footer ─────────────────────
    GARIS_Y_BOT = 697
    c.setStrokeColor(EMAS)
    c.setLineWidth(3)
    c.line(20 * mm, y(GARIS_Y_BOT), PAGE_W - 20 * mm, y(GARIS_Y_BOT))

    # Strip footer hijau gelap
    FOOTER_H = 10 * mm
    c.setFillColorRGB(0.04, 0.165, 0.063, alpha=0.85)
    c.rect(0, 0, PAGE_W, FOOTER_H, fill=1, stroke=0)
    c.setFont(FONT_NORMAL, 10)
    c.setFillColor(colors.HexColor("#b8e0bc"))
    c.drawCentredString(
        PAGE_W / 2, FOOTER_H / 2 - 3,
        "Kartu ini berlaku selama status keanggotaan aktif  \u2022  CBP-KPP DKAC Sugio")

    c.save()
    buf.seek(0)
    return buf
