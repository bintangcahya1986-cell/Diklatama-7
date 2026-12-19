"""Blueprint anggota: manajemen data keanggotaan (render tahap struktur)."""
from flask import Blueprint, redirect, render_template, url_for

from utils.auth import login_required

bp = Blueprint("anggota", __name__, url_prefix="/anggota")


@bp.route("/")
@login_required
def list_anggota():
    """Daftar anggota; tabel diisi pada tahap database anggota."""
    return render_template("anggota/list.html")


@bp.route("/tambah", methods=("GET", "POST"))
@login_required
def tambah():
    """Form tambah anggota; penyimpanan diimplementasikan pada tahap anggota."""
    return render_template("anggota/form.html", mode="tambah")


@bp.route("/<int:anggota_id>")
@login_required
def detail(anggota_id):
    """Detail anggota; data lengkap diisi pada tahap database anggota."""
    return render_template("anggota/detail.html", anggota_id=anggota_id)


@bp.route("/<int:anggota_id>/edit", methods=("GET", "POST"))
@login_required
def edit(anggota_id):
    """Form ubah anggota; penyimpanan diimplementasikan pada tahap anggota."""
    return render_template("anggota/form.html", mode="edit", anggota_id=anggota_id)


@bp.route("/<int:anggota_id>/hapus", methods=("POST",))
@login_required
def hapus(anggota_id):
    """Hapus anggota; diimplementasikan pada tahap database anggota."""
    return redirect(url_for("anggota.list_anggota"))
