"""Blueprint laporan: rekap dan ekspor Excel (render tahap struktur)."""
from flask import Blueprint, render_template

from utils.auth import login_required

bp = Blueprint("laporan", __name__, url_prefix="/laporan")


@bp.route("/")
@login_required
def index():
    """Halaman laporan; pilihan ekspor diisi pada tahap rekap dan ekspor Excel."""
    return render_template("laporan/index.html")


@bp.route("/kegiatan/<int:kegiatan_id>/excel")
@login_required
def ekspor_kegiatan(kegiatan_id):
    """Ekspor presensi per kegiatan; diisi pada tahap laporan."""
    return "TODO"


@bp.route("/anggota/<int:anggota_id>/excel")
@login_required
def ekspor_anggota(anggota_id):
    """Ekspor riwayat anggota; diisi pada tahap laporan."""
    return "TODO"
