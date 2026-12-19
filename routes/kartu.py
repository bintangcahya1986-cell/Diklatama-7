"""Blueprint kartu: QR code dan cetak ID Card anggota (render tahap struktur)."""
from flask import Blueprint, render_template

from utils.auth import login_required

bp = Blueprint("kartu", __name__, url_prefix="/kartu")


@bp.route("/<int:anggota_id>/qr")
@login_required
def qr(anggota_id):
    """Halaman QR code anggota; gambar QR diisi pada tahap manajemen QR."""
    return render_template("kartu/qr.html", anggota_id=anggota_id)


@bp.route("/<int:anggota_id>/id-card")
@login_required
def id_card(anggota_id):
    """Halaman cetak ID Card; desain kartu diisi pada tahap manajemen QR."""
    return render_template("kartu/id_card.html", anggota_id=anggota_id)


@bp.route("/<int:anggota_id>/terbitkan-ulang", methods=("POST",))
@login_required
def terbitkan_ulang(anggota_id):
    """Penerbitan ulang token; diisi pada tahap manajemen QR."""
    return "TODO"
