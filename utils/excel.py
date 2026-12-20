"""Utilitas ekspor laporan presensi SIP-CBP KPP ke Excel (.xlsx).

Membangun workbook openpyxl di memori lalu mengirimkannya sebagai unduhan.
Satu workbook berisi: sheet Data Peserta, satu sheet per materi, dan sheet
Rekapitulasi yang dihitung dari data presensi asli di SQLite.
"""
import io
import re
from datetime import datetime
from flask import send_file

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

# Gaya profesional: judul tebal, kepala tabel biru bertuliskan putih,
# border tipis pada seluruh tabel, filter aktif, dan header dibekukan.
_GARIS_TIPIS = Side(style="thin", color="B7BFC9")
_BORDER_TABEL = Border(left=_GARIS_TIPIS, right=_GARIS_TIPIS,
                       top=_GARIS_TIPIS, bottom=_GARIS_TIPIS)
_FONT_JUDUL = Font(bold=True, size=14, color="12365F")
_FONT_SUBJUDUL = Font(size=10, italic=True, color="6C757D")
_FONT_KEPALA = Font(bold=True, color="FFFFFF")
_ISI_KEPALA = PatternFill("solid", fgColor="1A4F8A")
_BARIS_DATA_GENAP = PatternFill("solid", fgColor="F4F7FB")
_SEJAJAR_KIRI = Alignment(horizontal="left", vertical="center")
_SEJAJAR_BAWAH = Alignment(vertical="center")


def _bersihkan_nama(teks, batas):
    """Membersihkan teks agar aman dipakai pada nama file maupun nama sheet."""
    teks = re.sub(r"[\\/:*?\"<>|\r\n]+", "-", str(teks or "")).strip(" -")
    return (teks or "TanpaNama")[:batas]


def _nama_sheet_baru(wb, nama):
    """Menghasilkan nama sheet unik, valid, dan maksimal 31 karakter."""
    dasar = _bersihkan_nama(nama, 28) or "Sheet"
    kandidat = dasar
    urutan = 2
    while kandidat in wb.sheetnames:
        kandidat = "{} {}".format(dasar[:26], urutan)
        urutan += 1
    return kandidat


def _tulis_kepala(ws, baris_kepala, kolom):
    """Menulis satu baris kepala tabel lengkap dengan gaya dan border."""
    for indeks, isi in enumerate(kolom, start=1):
        sel = ws.cell(row=baris_kepala, column=indeks, value=isi)
        sel.font = _FONT_KEPALA
        sel.fill = _ISI_KEPALA
        sel.border = _BORDER_TABEL
        sel.alignment = Alignment(horizontal="center", vertical="center")
    return baris_kepala


def _tulis_baris(ws, nomor_baris, nilai):
    """Menulis satu baris data dengan border dan selang-seling warna baris."""
    for indeks, isi in enumerate(nilai, start=1):
        sel = ws.cell(row=nomor_baris, column=indeks, value=isi)
        sel.border = _BORDER_TABEL
        sel.alignment = _SEJAJAR_KIRI if indeks != 1 else Alignment(
            horizontal="center", vertical="center")
        if nomor_baris % 2 == 0:
            sel.fill = _BARIS_DATA_GENAP


def _finalisasi_sheet(ws, jumlah_kolom, baris_kepala, baris_terakhir):
    """Menerapkan filter, freeze panes, dan lebar kolom otomatis."""
    huruf_akhir = get_column_letter(jumlah_kolom)
    ws.auto_filter.ref = "A{}:{}{}".format(baris_kepala, huruf_akhir, baris_terakhir)
    ws.freeze_panes = "A{}".format(baris_kepala + 1)
    for kolom in range(1, jumlah_kolom + 1):
        panjang = max(
            len(str(ws.cell(row=b, column=kolom).value or ""))
            for b in range(baris_kepala, baris_terakhir + 1)
        )
        ws.column_dimensions[get_column_letter(kolom)].width = \
            min(max(panjang + 2, 10), 42)


def _judul_sheet(ws, judul, subjudul):
    """Menulis judul dan subjudul laporan di bagian atas sheet."""
    ws.cell(row=1, column=1, value=judul).font = _FONT_JUDUL
    ws.cell(row=2, column=1, value=subjudul).font = _FONT_SUBJUDUL


def _jam_dari(waktu_presensi):
    """Mengubah stempel waktu SQLite (WIB) menjadi tampilan jam HH:MM:SS."""
    teks = str(waktu_presensi or "")
    # Format dari DB: YYYY-MM-DD HH:MM:SS
    if " " in teks:
        jam = teks.split(" ")[1]
        return jam[:8]  # HH:MM:SS
    return teks[:8] if teks else "-"


def _kirim(wb, nama_dasar):
    """Mengubah workbook menjadi respons unduhan .xlsx."""
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    nama_file = "Presensi_{}_{}.xlsx".format(
        _bersihkan_nama(nama_dasar, 60).replace(" ", "_"),
        datetime.now().strftime("%Y-%m-%d"),
    )
    return send_file(
        buffer, as_attachment=True, mimetype=(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
        download_name=nama_file,
    )


def ekspor_workbook_presensi(judul, subjudul, peserta, daftar_materi,
                             baris_presensi, nama_dasar):
    """Membangun workbook presensi multi-sheet untuk satu set pilihan data.

    - peserta: baris tabel anggota (muncul sekali pada sheet Data Peserta).
    - daftar_materi: baris materi (join kegiatan) yang ikut diekspor.
    - baris_presensi: baris presensi (join anggota/materi) sebagai dasar hitung.
    """
    wb = Workbook()

    # Peta presensi: (materi_id atau 0, anggota_id) -> baris presensi.
    peta = {}
    for baris in baris_presensi:
        kunci = (baris["materi_id"] or 0, baris["anggota_id"])
        peta[kunci] = baris

    # ---- Sheet 1: Data Peserta (setiap peserta hanya satu baris). ----
    ws = wb.active
    ws.title = _nama_sheet_baru(wb, "Data Peserta")
    _judul_sheet(ws, judul, subjudul)
    kolom_peserta = ["Nomor", "ID Peserta", "Nama Lengkap", "Jenis Kelamin",
                     "Nomor HP"]
    baris_kepala = 4
    _tulis_kepala(ws, baris_kepala, kolom_peserta)
    baris = baris_kepala + 1
    for nomor, p in enumerate(peserta, start=1):
        _tulis_baris(ws, baris, [
            nomor, p["nomor_identitas"], p["nama_lengkap"],
            "Laki-laki" if p["jenis_kelamin"] == "L" else (
                "Perempuan" if p["jenis_kelamin"] == "P" else "-"),
            p["nomor_hp"] or "-",
        ])
        baris += 1
    _finalisasi_sheet(ws, len(kolom_peserta), baris_kepala, max(baris - 1, baris_kepala))

    # ---- Sheet per materi: status kehadiran setiap peserta pada sesi itu. ----
    for m in daftar_materi:
        ws = wb.create_sheet(title=_nama_sheet_baru(
            wb, "{} - {}".format(m["nama_materi"], m["nama_kegiatan"])))
        _judul_sheet(
            ws,
            "Presensi Materi: {}".format(m["nama_materi"]),
            "{} | Pemateri: {} | Tanggal: {} | Jam: {}-{}".format(
                m["nama_kegiatan"], m["nama_pemateri"] or "-",
                m["tanggal_materi"] or m["tanggal_kegiatan"] or "-",
                m["jam_mulai"] or "-", m["jam_selesai"] or "-"),
        )
        kolom_materi = ["Nomor", "ID Peserta", "Nama Peserta", "Nama Materi",
                        "Nama Pemateri", "Tanggal", "Jam Kehadiran",
                        "Status Kehadiran", "Metode Presensi"]
        baris_kepala = 4
        _tulis_kepala(ws, baris_kepala, kolom_materi)
        baris = baris_kepala + 1
        tanggal_materi = m["tanggal_materi"] or m["tanggal_kegiatan"] or "-"
        for nomor, p in enumerate(peserta, start=1):
            catatan = peta.get((m["id"], p["id"]))
            if catatan is None:
                status, jam, metode = "Tidak Hadir", "-", "-"
            else:
                status = str(catatan["status_kehadiran"] or "hadir").title()
                jam = _jam_dari(catatan["waktu_presensi"])
                metode = "QR Code" if catatan["metode"] == "qr" else "Manual"
            # Format tanggal: DD-MM-YYYY
            tgl_str = str(tanggal_materi)
            if len(tgl_str) == 10 and tgl_str[4] == "-":
                tgl_str = "{}-{}-{}".format(tgl_str[8:10], tgl_str[5:7], tgl_str[0:4])
            jam_wib = (jam + " WIB") if jam != "-" else "-"
            _tulis_baris(ws, baris, [
                nomor, p["nomor_identitas"], p["nama_lengkap"],
                m["nama_materi"], m["nama_pemateri"] or "-", tgl_str,
                jam_wib, status, metode,
            ])
            baris += 1
        _finalisasi_sheet(ws, len(kolom_materi), baris_kepala,
                          max(baris - 1, baris_kepala))

    # ---- Sheet terakhir: Rekapitulasi dari data presensi yang sebenarnya. ----
    ws = wb.create_sheet(title=_nama_sheet_baru(wb, "Rekapitulasi"))
    _judul_sheet(ws, "Rekapitulasi Kehadiran Peserta",
                 "Dihitung otomatis dari {} materi dalam laporan ini.".format(
                     len(daftar_materi)))
    kolom_rekap = ["Nomor", "ID Peserta", "Nama Peserta", "Jumlah Materi",
                   "Jumlah Hadir", "Jumlah Izin", "Jumlah Sakit",
                   "Jumlah Tidak Hadir", "Persentase Kehadiran"]
    baris_kepala = 4
    _tulis_kepala(ws, baris_kepala, kolom_rekap)
    baris = baris_kepala + 1
    for nomor, p in enumerate(peserta, start=1):
        hadir = izin = sakit = 0
        for m in daftar_materi:
            catatan = peta.get((m["id"], p["id"]))
            if catatan is None:
                continue
            status = catatan["status_kehadiran"]
            if status == "hadir":
                hadir += 1
            elif status == "izin":
                izin += 1
            elif status == "sakit":
                sakit += 1
        jumlah = len(daftar_materi)
        tidak_hadir = max(0, jumlah - (hadir + izin + sakit))
        persen = round(hadir * 100.0 / jumlah, 1) if jumlah else 0
        _tulis_baris(ws, baris, [
            nomor, p["nomor_identitas"], p["nama_lengkap"], jumlah,
            hadir, izin, sakit, tidak_hadir, persen,
        ])
        sel_persen = ws.cell(row=baris, column=len(kolom_rekap))
        sel_persen.number_format = "0.0"
        baris += 1
    _finalisasi_sheet(ws, len(kolom_rekap), baris_kepala,
                      max(baris - 1, baris_kepala))

    return _kirim(wb, nama_dasar)


def ekspor_riwayat_anggota(item_anggota, riwayat):
    """Ekspor satu sheet riwayat kehadiran satu peserta (fitur lama tetap ada)."""
    wb = Workbook()
    ws = wb.active
    ws.title = _nama_sheet_baru(wb, "Riwayat")
    _judul_sheet(
        ws, "Riwayat Kehadiran Anggota",
        "{} ({}) - {}".format(item_anggota["nama_lengkap"],
                              item_anggota["nomor_identitas"],
                              item_anggota["status_keanggotaan"]),
    )
    kolom = ["Nomor", "Nama Kegiatan", "Nama Materi", "Tanggal Kegiatan",
             "Jam Kehadiran", "Status Kehadiran", "Metode"]
    baris_kepala = 4
    _tulis_kepala(ws, baris_kepala, kolom)
    baris = baris_kepala + 1
    for nomor, baris_data in enumerate(riwayat, start=1):
        _tulis_baris(ws, baris, [
            nomor, baris_data["nama_kegiatan"],
            baris_data["nama_materi"] or "-",
            str(baris_data["tanggal_kegiatan"]),
            _jam_dari(baris_data["waktu_presensi"]),
            str(baris_data["status_kehadiran"] or "hadir").title(),
            "QR Code" if baris_data["metode"] == "qr" else "Manual",
        ])
        baris += 1
    _finalisasi_sheet(ws, len(kolom), baris_kepala, max(baris - 1, baris_kepala))
    return _kirim(wb, "Riwayat_{}".format(item_anggota["nomor_identitas"]))


def ekspor_rekap_anggota(daftar_anggota, hitung_kehadiran):
    """Ekspor satu sheet rekap seluruh peserta (fitur lama tetap ada)."""
    wb = Workbook()
    ws = wb.active
    ws.title = _nama_sheet_baru(wb, "Rekap Anggota")
    _judul_sheet(ws, "Rekap Kehadiran Anggota", "CBP-KPP DKAC Sugio")
    kolom = ["Nomor", "ID Peserta", "Nama Lengkap", "Jabatan",
             "Asal Ranting", "Status", "Jumlah Kehadiran"]
    baris_kepala = 4
    _tulis_kepala(ws, baris_kepala, kolom)
    baris = baris_kepala + 1
    for nomor, item in enumerate(daftar_anggota, start=1):
        _tulis_baris(ws, baris, [
            nomor, item["nomor_identitas"], item["nama_lengkap"],
            item["jabatan"] or "-", item["asal_ranting"] or "-",
            item["status_keanggotaan"], hitung_kehadiran(item["id"]),
        ])
        baris += 1
    _finalisasi_sheet(ws, len(kolom), baris_kepala, max(baris - 1, baris_kepala))
    return _kirim(wb, "Rekap_Anggota")
