"""Blueprint laporan: rekap kehadiran per materi dan ekspor Excel.

Empat pilihan ekspor: seluruh kegiatan, satu kegiatan, satu materi, dan
rentang tanggal. Semua memakai data asli dari SQLite dan tidak mengubah
database sama sekali.
"""
from datetime import datetime
from flask import (Blueprint, abort, render_template, request,
                   session, url_for)

from models import aktivitas, anggota, kegiatan, materi, presensi
from utils import excel
from utils.auth import login_required

bp = Blueprint("laporan", __name__, url_prefix="/laporan")

# Batas tanggal wajar untuk validasi form rentang tanggal.
_POLA_TANGGAL = "%Y-%m-%d"



def _peserta_aktif():
    """Daftar peserta (anggota aktif) yang menjadi dasar sheet Data Peserta."""
    return [b for b in anggota.get_all_anggota()
            if b["status_keanggotaan"] == "aktif"]


def _jumlah_kehadiran(anggota_id):
    """Menghitung berapa kali seorang peserta tercatat hadir."""
    return len([b for b in presensi.get_riwayat_anggota(anggota_id)
                if b["status_kehadiran"] == "hadir"])


def _kirim_workbook(daftar_materi, judul, subjudul, nama_dasar):
    """Menyusun workbook dari materi terpilih lalu mencatat aktivitasnya."""
    if daftar_materi:
        baris = presensi.get_presensi_by_kegiatan_ids(
            sorted({m["kegiatan_id"] for m in daftar_materi}))
    else:
        baris = []
    aktivitas.log_aktivitas(
        session["user_id"], "ekspor_laporan", judul)
    return excel.ekspor_workbook_presensi(
        judul, subjudul, _peserta_aktif(), daftar_materi, baris, nama_dasar)


@bp.route("/")
@login_required
def index():
    """Halaman rekap: kegiatan, materi, jumlah hadir, dan tautan ekspor."""
    ringkas = []
    for item in kegiatan.get_all_kegiatan():
        daftar_materi = materi.get_materi_lengkap_by_kegiatan(item["id"])
        hadir = presensi.get_presensi_by_kegiatan(item["id"])
        jumlah_hadir = sum(
            1 for b in hadir if b["status_kehadiran"] == "hadir")
        ringkas.append({
            "kegiatan": item,
            "jumlah_materi": len(daftar_materi),
            "jumlah_hadir": jumlah_hadir,
            "daftar_materi": daftar_materi,
        })
    semua_anggota = anggota.get_all_anggota()
    total_hadir = presensi.get_total_kehadiran()
    return render_template(
        "laporan/index.html",
        daftar_kegiatan=ringkas,
        daftar_anggota=semua_anggota,
        total_hadir=total_hadir,
        hitung_kehadiran=_jumlah_kehadiran,
        url_for=url_for,
    )


@bp.route("/ekspor")
@login_required
def ekspor_semua():
    """Ekspor presensi seluruh kegiatan menjadi satu workbook multi-sheet."""
    semua_materi = materi.get_semua_materi_lengkap()
    return _kirim_workbook(
        semua_materi,
        "Laporan Presensi Seluruh Kegiatan",
        "CBP-KPP DKAC Sugio - dibuat {}".format(
            datetime.now().strftime("%d-%m-%Y %H:%M")),
        "SemuaKegiatan")


@bp.route("/kegiatan/<int:kegiatan_id>/excel")
@login_required
def ekspor_kegiatan(kegiatan_id):
    """Ekspor workbook satu kegiatan berisi semua materi di dalamnya."""
    item = kegiatan.get_kegiatan_by_id(kegiatan_id)
    if item is None:
        abort(404)
    daftar_materi = materi.get_materi_lengkap_by_kegiatan(kegiatan_id)
    return _kirim_workbook(
        daftar_materi,
        "Laporan Presensi Kegiatan: {}".format(item["nama_kegiatan"]),
        "{} | {} | Lokasi: {}".format(
            item["nama_kegiatan"], item["tanggal_kegiatan"],
            item["lokasi"] or "-"),
        "{}_{}".format(item["nama_kegiatan"], item["tanggal_kegiatan"]))


@bp.route("/anggota/<int:anggota_id>/excel")
@login_required
def ekspor_anggota(anggota_id):
    """Unduh riwayat kehadiran satu peserta dalam format Excel (fitur lama)."""
    item = anggota.get_anggota_by_id(anggota_id)
    if item is None:
        abort(404)
    riwayat = presensi.get_riwayat_anggota(anggota_id)
    aktivitas.log_aktivitas(
        session["user_id"], "ekspor_laporan",
        "Ekspor riwayat anggota {}".format(item["nomor_identitas"]),
    )
    return excel.ekspor_riwayat_anggota(item, riwayat)


@bp.route("/rekap-anggota/excel")
@login_required
def ekspor_rekap():
    """Unduh rekap seluruh peserta beserta jumlah kehadirannya (fitur lama)."""
    semua = anggota.get_all_anggota()
    aktivitas.log_aktivitas(
        session["user_id"], "ekspor_laporan",
        "Ekspor rekap kehadiran seluruh anggota",
    )
    return excel.ekspor_rekap_anggota(semua, _jumlah_kehadiran)


@bp.route("/materi/<int:materi_id>/excel")
@login_required
def ekspor_materi(materi_id):
    """Ekspor workbook satu materi beserta rekapitulasinya."""
    daftar_semua = materi.get_semua_materi_lengkap()
    sesi = next((m for m in daftar_semua if m["id"] == materi_id), None)
    if sesi is None:
        abort(404)
    return _kirim_workbook(
        [sesi],
        "Laporan Presensi Materi: {}".format(sesi["nama_materi"]),
        "{} | Kegiatan: {} | Tanggal: {}".format(
            sesi["nama_materi"], sesi["nama_kegiatan"],
            sesi["tanggal_materi"] or sesi["tanggal_kegiatan"] or "-"),
        "{}_{}".format(sesi["nama_kegiatan"], sesi["nama_materi"]))


@bp.route("/rentang-tanggal/excel")
@login_required
def ekspor_rentang():
    """Ekspor workbook materi yang tanggalnya berada dalam rentang tertentu."""
    dari = request.args.get("dari", "").strip()
    sampai = request.args.get("sampai", "").strip()
    try:
        datetime.strptime(dari, _POLA_TANGGAL)
        datetime.strptime(sampai, _POLA_TANGGAL)
    except ValueError:
        abort(400)
    daftar_materi = materi.get_materi_lengkap_rentang(dari, sampai)
    return _kirim_workbook(
        daftar_materi,
        "Laporan Presensi Rentang Tanggal",
        "Periode {} s.d. {}".format(dari, sampai),
        "Rentang_{}_sd_{}".format(dari, sampai))
