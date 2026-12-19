"""Blueprint kegiatan: manajemen kegiatan organisasi (render tahap struktur)."""
from flask import Blueprint, redirect, render_template, url_for

from utils.auth import login_required

bp = Blueprint("kegiatan", __name__, url_prefix="/kegiatan")


@bp.route("/")
@login_required
def list_kegiatan():
    """Daftar kegiatan; tabel diisi pada tahap manajemen kegiatan."""
    return render_template("kegiatan/list.html")


@bp.route("/tambah", methods=("GET", "POST"))
@login_required
def tambah():
    """Form tambah kegiatan; penyimpanan diimplementasikan pada tahap kegiatan."""
    return render_template("kegiatan/form.html", mode="tambah")


@bp.route("/<int:kegiatan_id>/edit", methods=("GET", "POST"))
@login_required
def edit(kegiatan_id):
    """Form ubah kegiatan; penyimpanan diimplementasikan pada tahap kegiatan."""
    return render_template("kegiatan/form.html", mode="edit", kegiatan_id=kegiatan_id)


@bp.route("/<int:kegiatan_id>/hapus", methods=("POST",))
@login_required
def hapus(kegiatan_id):
    """Hapus kegiatan; diimplementasikan pada tahap manajemen kegiatan."""
    return redirect(url_for("kegiatan.list_kegiatan"))
