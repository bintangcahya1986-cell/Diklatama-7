"""Blueprint kegiatan: manajemen kegiatan organisasi."""
from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, session, url_for)

from models import aktivitas, kegiatan, materi, presensi
from utils.auth import login_required

bp = Blueprint("kegiatan", __name__, url_prefix="/kegiatan")

# Status kegiatan yang diizinkan skema database, dipakai di form template.
STATUS_KEGIATAN = ["terjadwal", "berlangsung", "selesai", "dibatalkan"]


def _ambil_data_form():
    """Mengambil field kegiatan dari form POST."""
    return {
        "nama_kegiatan": request.form.get("nama_kegiatan", "").strip(),
        "tanggal_kegiatan": request.form.get("tanggal_kegiatan", "").strip(),
        "lokasi": request.form.get("lokasi", "").strip() or None,
        "keterangan": request.form.get("keterangan", "").strip() or None,
        "status": request.form.get("status", "terjadwal"),
    }


@bp.route("/")
@login_required
def list_kegiatan():
    """Daftar seluruh kegiatan beserta jumlah materi dan peserta hadir."""
    ringkas = []
    for item in kegiatan.get_all_kegiatan():
        hadir = presensi.get_presensi_by_kegiatan(item["id"])
        ringkas.append({
            "kegiatan": item,
            "jumlah_hadir": len(hadir),
            "jumlah_materi": len(
                materi.get_materi_lengkap_by_kegiatan(item["id"])),
        })
    return render_template("kegiatan/list.html", daftar_kegiatan=ringkas)


@bp.route("/tambah", methods=("GET", "POST"))
@login_required
def tambah():
    """Form tambah kegiatan dengan validasi nama dan tanggal."""
    error = None
    if request.method == "POST":
        data = _ambil_data_form()
        if not data["nama_kegiatan"] or not data["tanggal_kegiatan"]:
            error = "Nama dan tanggal kegiatan wajib diisi."
        elif data["status"] not in STATUS_KEGIATAN:
            error = "Status kegiatan tidak valid."
        else:
            kegiatan.create_kegiatan(
                data["nama_kegiatan"], data["tanggal_kegiatan"],
                lokasi=data["lokasi"], keterangan=data["keterangan"],
                status=data["status"],
            )
            aktivitas.log_aktivitas(
                session["user_id"], "tambah_kegiatan",
                "Menambah kegiatan {}".format(data["nama_kegiatan"]),
            )
            flash("Kegiatan berhasil ditambahkan.", "success")
            return redirect(url_for("kegiatan.list_kegiatan"))
    return render_template("kegiatan/form.html", mode="tambah",
                           data={}, error=error, status_tersedia=STATUS_KEGIATAN)


@bp.route("/<int:kegiatan_id>/edit", methods=("GET", "POST"))
@login_required
def edit(kegiatan_id):
    """Form ubah kegiatan, termasuk mengganti status pelaksanaan."""
    item = kegiatan.get_kegiatan_by_id(kegiatan_id)
    if item is None:
        abort(404)
    error = None
    data = dict(item) if request.method == "GET" else _ambil_data_form()
    if request.method == "POST":
        if not data["nama_kegiatan"] or not data["tanggal_kegiatan"]:
            error = "Nama dan tanggal kegiatan wajib diisi."
        elif data["status"] not in STATUS_KEGIATAN:
            error = "Status kegiatan tidak valid."
        else:
            kegiatan.update_kegiatan(
                kegiatan_id, data["nama_kegiatan"], data["tanggal_kegiatan"],
                lokasi=data["lokasi"], keterangan=data["keterangan"],
                status=data["status"],
            )
            aktivitas.log_aktivitas(
                session["user_id"], "ubah_kegiatan",
                "Mengubah kegiatan {}".format(data["nama_kegiatan"]),
            )
            flash("Data kegiatan berhasil diperbarui.", "success")
            return redirect(url_for("kegiatan.list_kegiatan"))
    return render_template("kegiatan/form.html", mode="edit", data=data,
                          kegiatan_id=kegiatan_id, error=error,
                          status_tersedia=STATUS_KEGIATAN)


@bp.route("/<int:kegiatan_id>/hapus", methods=("POST",))
@login_required
def hapus(kegiatan_id):
    """Hapus kegiatan; presensi terkait ikut terhapus lewat CASCADE."""
    item = kegiatan.get_kegiatan_by_id(kegiatan_id)
    if item is not None:
        kegiatan.delete_kegiatan(kegiatan_id)
        aktivitas.log_aktivitas(
            session["user_id"], "hapus_kegiatan",
            "Menghapus kegiatan {}".format(item["nama_kegiatan"]),
        )
        flash("Kegiatan berhasil dihapus.", "success")
    return redirect(url_for("kegiatan.list_kegiatan"))
