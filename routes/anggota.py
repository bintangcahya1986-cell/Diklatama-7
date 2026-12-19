"""Blueprint anggota: manajemen data keanggotaan CBP-KPP DKAC Sugio."""
from flask import (Blueprint, abort, flash, redirect, render_template,
                    request, session, url_for)

from models import aktivitas, anggota, presensi
from utils.auth import login_required

bp = Blueprint("anggota", __name__, url_prefix="/anggota")


def _ambil_data_form():
    """Mengambil dan menormalkan field anggota dari form POST."""
    data = {
        "nomor_identitas": request.form.get("nomor_identitas", "").strip(),
        "nama_lengkap": request.form.get("nama_lengkap", "").strip(),
        "jenis_kelamin": request.form.get("jenis_kelamin", "").strip() or None,
        "tempat_lahir": request.form.get("tempat_lahir", "").strip() or None,
        "tanggal_lahir": request.form.get("tanggal_lahir", "").strip() or None,
        "alamat": request.form.get("alamat", "").strip() or None,
        "nomor_hp": request.form.get("nomor_hp", "").strip() or None,
        "jabatan": request.form.get("jabatan", "").strip() or None,
        "asal_ranting": request.form.get("asal_ranting", "").strip() or None,
        "jenjang_kaderisasi": request.form.get("jenjang_kaderisasi", "").strip() or None,
        "tahun_gabung": None,
        "status_keanggotaan": request.form.get("status_keanggotaan", "aktif"),
    }
    tahun = request.form.get("tahun_gabung", "").strip()
    if tahun.isdigit():
        data["tahun_gabung"] = int(tahun)
    return data


@bp.route("/")
@login_required
def list_anggota():
    """Daftar anggota dengan pencarian nama, nomor identitas, atau jabatan."""
    kata_kunci = request.args.get("cari", "").strip()
    if kata_kunci:
        daftar = anggota.search_anggota(kata_kunci)
    else:
        daftar = anggota.get_all_anggota()
    return render_template(
        "anggota/list.html",
        daftar_anggota=daftar,
        kata_kunci=kata_kunci,
    )


@bp.route("/tambah", methods=("GET", "POST"))
@login_required
def tambah():
    """Form tambah anggota; nomor identitas otomatis bila dibiarkan kosong."""
    data = {}
    error = None
    if request.method == "POST":
        data = _ambil_data_form()
        if not data["nama_lengkap"]:
            error = "Nama lengkap wajib diisi."
        else:
            try:
                anggota.create_anggota(data)
            except Exception:
                error = "Nomor identitas sudah dipakai anggota lain."
            else:
                aktivitas.log_aktivitas(
                    session["user_id"], "tambah_anggota",
                    "Menambah anggota {}".format(data["nama_lengkap"]),
                )
                flash("Anggota {} berhasil ditambahkan.".format(data["nama_lengkap"]), "success")
                return redirect(url_for("anggota.list_anggota"))
    nomor_berikutnya = anggota.get_next_nomor_identitas()
    return render_template(
        "anggota/form.html", mode="tambah", data=data, error=error,
        nomor_berikutnya=nomor_berikutnya,
    )


@bp.route("/<int:anggota_id>")
@login_required
def detail(anggota_id):
    """Detail anggota beserta riwayat kehadiran lintas kegiatan."""
    item = anggota.get_anggota_by_id(anggota_id)
    if item is None:
        abort(404)
    riwayat = presensi.get_riwayat_anggota(anggota_id)
    return render_template("anggota/detail.html", anggota=item, riwayat=riwayat)


@bp.route("/<int:anggota_id>/edit", methods=("GET", "POST"))
@login_required
def edit(anggota_id):
    """Form ubah data anggota; nomor identitas permanen dan tidak diubah."""
    item = anggota.get_anggota_by_id(anggota_id)
    if item is None:
        abort(404)
    error = None
    data = dict(item) if request.method == "GET" else _ambil_data_form()
    if request.method == "POST":
        if not data["nama_lengkap"]:
            error = "Nama lengkap wajib diisi."
        else:
            anggota.update_anggota(anggota_id, data)
            aktivitas.log_aktivitas(
                session["user_id"], "ubah_anggota",
                "Mengubah data anggota {}".format(data["nama_lengkap"]),
            )
            flash("Data anggota berhasil diperbarui.", "success")
            return redirect(url_for("anggota.detail", anggota_id=anggota_id))
    return render_template(
        "anggota/form.html", mode="edit", data=data, error=error,
        anggota_id=anggota_id, nomor_identitas=item["nomor_identitas"],
    )


@bp.route("/<int:anggota_id>/hapus", methods=("POST",))
@login_required
def hapus(anggota_id):
    """Hapus anggota; presensi dan token QR ikut terhapus lewat CASCADE."""
    item = anggota.get_anggota_by_id(anggota_id)
    if item is not None:
        anggota.delete_anggota(anggota_id)
        aktivitas.log_aktivitas(
            session["user_id"], "hapus_anggota",
            "Menghapus anggota {}".format(item["nama_lengkap"]),
        )
        flash("Anggota {} berhasil dihapus.".format(item["nama_lengkap"]), "success")
    return redirect(url_for("anggota.list_anggota"))
