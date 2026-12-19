"""Blueprint presensi: pemindaian QR dan pencatatan manual (render tahap struktur)."""
from flask import Blueprint, render_template

from utils.auth import login_required

bp = Blueprint("presensi", __name__, url_prefix="/presensi")


@bp.route("/scan")
@login_required
def scan():
    """Halaman pemindaian QR lewat kamera; scanner diisi tahap presensi QR."""
    return render_template("presensi/scan.html")


@bp.route("/proses", methods=("POST",))
@login_required
def proses():
    """Endpoint validasi token dan pencatatan kehadiran; diisi tahap presensi."""
    return "TODO"


@bp.route("/manual", methods=("GET", "POST"))
@login_required
def manual():
    """Form presensi manual; pencatatan diisi pada tahap presensi QR."""
    return render_template("presensi/manual.html")
