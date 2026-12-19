"""Blueprint materi: pengelolaan sesi materi dan pemateri satu kegiatan."""
from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, session, url_for)

from models import aktivitas, kegiatan, materi, presensi as presensi_model
from utils.auth import login_required

bp = Blueprint("materi", __name__, url_prefix="/materi")


def _ambil_data_form():
    """Mengambil dan menormalkan field materi dari form POST."""
    return {
        "nama_materi": request.form.get("nama_materi", "").strip(),
        "nama_pemateri": request.form.get("nama_pemateri", "").strip() or None,
        "tanggal_materi": request.form.get("tanggal_materi", "").strip() or None,
        "jam_mulai": request.form.get("jam_mulai", "").strip() or None,
        "jam_selesai": request.form.get("jam_selesai", "").strip() or None,
        "keterangan": request.form.get("keterangan", "").strip() or None,
    }


def _kegiatan_valid(kegiatan_id):
    """Memastikan kegiatan induk ada; menghentikan 404 bila tidak."""
    item = kegiatan.get_kegiatan_by_id(kegiatan_id)
    if item is None:
        abort(404)
    return item


@bp.route("/kegiatan/<int:kegiatan_id>")
@login_required
def daftar(kegiatan_id):
    """Daftar materi satu kegiatan lengkap dengan jumlah peserta hadir."""
    item = _kegiatan_valid(kegiatan_id)
    daftar = []
    for baris in materi.get_materi_lengkap_by_kegiatan(kegiatan_id):
        hadir = presensi_model.get_presensi_by_materi(baris["id"])
        daftar.append({"materi": baris, "jumlah_hadir": len(hadir)})
    return render_template("materi/list.html", kegiatan=item, daftar_materi=daftar)


@bp.route("/kegiatan/<int:kegiatan_id>/tambah", methods=("POST",))
@login_required
def tambah(kegiatan_id):
    """Menambah satu sesi materi pada kegiatan terkait."""
    item = _kegiatan_valid(kegiatan_id)
    data = _ambil_data_form()
    if not data["nama_materi"]:
        flash("Nama materi wajib diisi.", "error")
    else:
        materi.create_materi(kegiatan_id, data["nama_materi"],
                             nama_pemateri=data["nama_pemateri"],
                             tanggal_materi=data["tanggal_materi"],
                             jam_mulai=data["jam_mulai"],
                             jam_selesai=data["jam_selesai"],
                             keterangan=data["keterangan"])
        aktivitas.log_aktivitas(
            session["user_id"], "tambah_materi",
            "Menambah materi {} pada {}".format(
                data["nama_materi"], item["nama_kegiatan"]),
        )
        flash("Materi berhasil ditambahkan.", "success")
    return redirect(url_for("materi.daftar", kegiatan_id=kegiatan_id))


@bp.route("/<int:materi_id>/edit", methods=("GET", "POST"))
@login_required
def edit(materi_id):
    """Mengubah data satu materi (nama, pemateri, jadwal, keterangan)."""
    item = materi.get_materi_by_id(materi_id)
    if item is None:
        abort(404)
    induk = _kegiatan_valid(item["kegiatan_id"])
    error = None
    data = dict(item) if request.method == "GET" else _ambil_data_form()
    if request.method == "POST":
        if not data["nama_materi"]:
            error = "Nama materi wajib diisi."
        else:
            materi.update_materi(
                materi_id, data["nama_materi"],
                nama_pemateri=data["nama_pemateri"],
                tanggal_materi=data["tanggal_materi"],
                jam_mulai=data["jam_mulai"], jam_selesai=data["jam_selesai"],
                keterangan=data["keterangan"],
            )
            aktivitas.log_aktivitas(
                session["user_id"], "ubah_materi",
                "Mengubah materi {}".format(data["nama_materi"]),
            )
            flash("Data materi berhasil diperbarui.", "success")
            return redirect(url_for("materi.daftar", kegiatan_id=induk["id"]))
    return render_template("materi/form.html", mode="edit", data=data,
                           materi_id=materi_id, kegiatan=induk, error=error)


@bp.route("/<int:materi_id>/hapus", methods=("POST",))
@login_required
def hapus(materi_id):
    """Menghapus materi; presensi materi itu ikut terhapus lewat CASCADE."""
    item = materi.get_materi_by_id(materi_id)
    if item is not None:
        materi.delete_materi(materi_id)
        aktivitas.log_aktivitas(
            session["user_id"], "hapus_materi",
            "Menghapus materi {}".format(item["nama_materi"]),
        )
        flash("Materi berhasil dihapus.", "success")
        return redirect(url_for("materi.daftar", kegiatan_id=item["kegiatan_id"]))
    return redirect(url_for("kegiatan.list_kegiatan"))
