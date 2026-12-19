"""Blueprint anggota: manajemen data keanggotaan CBP-KPP DKAC Sugio."""
import os

from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, session, url_for)

from config import Config
from models import aktivitas, anggota, presensi
from utils import foto as foto_util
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


def _proses_foto(item_lama, nomor_identitas):
    """Memeriksa file upload foto dan menyimpannya; mengembalikan (path, error).

    Bila tidak ada file baru, path diambil dari item_lama (tidak dihapus).
    Bila ada file baru, file lama dihapus lalu file baru disimpan.
    """
    file_obj = request.files.get("foto")
    if file_obj is None or file_obj.filename == "":
        # Tidak ada upload baru: pertahankan foto lama.
        foto_lama = item_lama["foto"] if item_lama else None
        return foto_lama, None

    path, err = foto_util.simpan_foto(file_obj, nomor_identitas)
    if err:
        return None, err
    # Hapus file lama (bila ada) setelah file baru tersimpan.
    if item_lama and (dict(item_lama).get("foto") if hasattr(item_lama, "keys") else item_lama.get("foto")):
        foto_util.hapus_foto_lama(nomor_identitas)
    return path, None


@bp.route("/")
@login_required
def list_anggota():
    """Daftar anggota dengan pencarian nama, nomor identitas, atau jabatan."""
    kata_kunci = request.args.get("cari", "").strip()
    daftar = (anggota.search_anggota(kata_kunci) if kata_kunci
              else anggota.get_all_anggota())
    return render_template("anggota/list.html", daftar_anggota=daftar,
                           kata_kunci=kata_kunci)


@bp.route("/tambah", methods=("GET", "POST"))
@login_required
def tambah():
    """Form tambah anggota dengan upload foto opsional."""
    data = {}
    error = None
    if request.method == "POST":
        data = _ambil_data_form()
        if not data["nama_lengkap"]:
            error = "Nama lengkap wajib diisi."
        else:
            # Tentukan nomor identitas terlebih dahulu agar nama file foto bisa
            # dihitung sebelum menyimpan ke database.
            nomor = data["nomor_identitas"] or anggota.get_next_nomor_identitas()
            data["nomor_identitas"] = nomor

            path_foto, err_foto = _proses_foto(None, nomor)
            if err_foto:
                error = err_foto
            else:
                if path_foto:
                    data["foto"] = path_foto
                try:
                    anggota.create_anggota(data)
                except Exception:
                    error = "Nomor identitas sudah dipakai anggota lain."
                else:
                    aktivitas.log_aktivitas(
                        session["user_id"], "tambah_anggota",
                        "Menambah anggota {}".format(data["nama_lengkap"]),
                    )
                    flash("Anggota {} berhasil ditambahkan.".format(
                        data["nama_lengkap"]), "success")
                    return redirect(url_for("anggota.list_anggota"))

    nomor_berikutnya = anggota.get_next_nomor_identitas()
    return render_template("anggota/form.html", mode="tambah", data=data,
                           error=error, nomor_berikutnya=nomor_berikutnya)


@bp.route("/<int:anggota_id>")
@login_required
def detail(anggota_id):
    """Detail anggota beserta foto profil dan riwayat kehadiran."""
    item = anggota.get_anggota_by_id(anggota_id)
    if item is None:
        abort(404)
    riwayat = presensi.get_riwayat_anggota(anggota_id)
    return render_template("anggota/detail.html", anggota=item, riwayat=riwayat)


@bp.route("/<int:anggota_id>/edit", methods=("GET", "POST"))
@login_required
def edit(anggota_id):
    """Form ubah data anggota dengan opsi ganti foto."""
    item = anggota.get_anggota_by_id(anggota_id)
    if item is None:
        abort(404)
    error = None
    data = dict(item) if request.method == "GET" else _ambil_data_form()
    if request.method == "POST":
        if not data["nama_lengkap"]:
            error = "Nama lengkap wajib diisi."
        else:
            path_foto, err_foto = _proses_foto(item, item["nomor_identitas"])
            if err_foto:
                error = err_foto
            else:
                data["foto"] = path_foto
                anggota.update_anggota(anggota_id, data)
                aktivitas.log_aktivitas(
                    session["user_id"], "ubah_anggota",
                    "Mengubah data anggota {}".format(data["nama_lengkap"]),
                )
                flash("Data anggota berhasil diperbarui.", "success")
                return redirect(url_for("anggota.detail", anggota_id=anggota_id))
    return render_template("anggota/form.html", mode="edit", data=data,
                           error=error, anggota_id=anggota_id,
                           nomor_identitas=item["nomor_identitas"])


@bp.route("/<int:anggota_id>/hapus-foto", methods=("POST",))
@login_required
def hapus_foto(anggota_id):
    """Menghapus foto profil seorang anggota tanpa menghapus data anggotanya."""
    item = anggota.get_anggota_by_id(anggota_id)
    if item is None:
        abort(404)
    if item["foto"]:
        foto_util.hapus_foto_lama(item["nomor_identitas"])
        anggota.update_anggota(anggota_id, {"foto": None})
        flash("Foto profil berhasil dihapus.", "success")
    return redirect(url_for("anggota.edit", anggota_id=anggota_id))


@bp.route("/<int:anggota_id>/hapus", methods=("POST",))
@login_required
def hapus(anggota_id):
    """Hapus anggota beserta foto, presensi, dan token QR-nya."""
    item = anggota.get_anggota_by_id(anggota_id)
    if item is not None:
        if item["foto"]:
            foto_util.hapus_foto_lama(item["nomor_identitas"])
        anggota.delete_anggota(anggota_id)
        aktivitas.log_aktivitas(
            session["user_id"], "hapus_anggota",
            "Menghapus anggota {}".format(item["nama_lengkap"]),
        )
        flash("Anggota {} berhasil dihapus.".format(item["nama_lengkap"]),
              "success")
    return redirect(url_for("anggota.list_anggota"))
