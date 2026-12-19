"""Blueprint dashboard: ringkasan statistik dan aktivitas terbaru."""
from flask import Blueprint, redirect, render_template, url_for

from models import aktivitas, anggota, kegiatan, presensi
from utils.auth import login_required

bp = Blueprint("dashboard", __name__)


@bp.route("/")
@login_required
def root():
    """Alias halaman muka menuju dashboard."""
    return redirect(url_for("dashboard.index"))


@bp.route("/dashboard")
@login_required
def index():
    """Halaman dashboard utama dengan kartu statistik dan aktivitas terbaru."""
    total_anggota = len(anggota.get_all_anggota())
    total_kegiatan = len(kegiatan.get_all_kegiatan())
    total_kehadiran = presensi.get_total_kehadiran()

    # Ketidakhadiran = kehadiran yang diharapkan pada kegiatan terlaksana
    # (anggota aktif x kegiatan terlaksana) dikurangi kehadiran nyata.
    kehadiran_diharapkan = (anggota.get_jumlah_anggota_aktif()
                             * kegiatan.get_jumlah_kegiatan_terlaksana())
    total_ketidakhadiran = max(0, kehadiran_diharapkan - total_kehadiran)

    aktivitas_terbaru = aktivitas.get_recent_aktivitas(5)
    # Nilai statistik dikirim sebagai variabel tunggal agar template mudah dibaca.
    return render_template(
        "dashboard/index.html",
        total_anggota=total_anggota,
        total_kegiatan=total_kegiatan,
        total_kehadiran=total_kehadiran,
        total_ketidakhadiran=total_ketidakhadiran,
        aktivitas_terbaru=aktivitas_terbaru,
    )


@bp.route("/presensi/cepat")
@login_required
def presensi_cepat():
    """Pintasan presensi; diarahkan ke halaman pemindaian QR."""
    return redirect(url_for("presensi.scan"))
