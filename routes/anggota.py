"""Blueprint anggota: manajemen data keanggotaan CBP-KPP DKAC Sugio."""
from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, session, url_for)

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


def _proses_foto(item_lama, anggota_id):
    """Memeriksa file upload foto dan menyimpannya berdasarkan anggota_id.

    Bila tidak ada file baru, pertahankan path foto lama.
    Bila ada file baru, foto lama peserta ini dihapus dulu (via simpan_foto),
    lalu file baru disimpan dengan nama berbasis anggota_id.
    Peserta lain dengan nomor identitas sama tidak terpengaruh sama sekali.
    """
    file_obj = request.files.get("foto")
    if file_obj is None or file_obj.filename == "":
        foto_lama = None
        if item_lama:
            keys = item_lama.keys() if hasattr(item_lama, "keys") else []
            foto_lama = item_lama["foto"] if "foto" in keys else None
        return foto_lama, None

    # simpan_foto menghapus foto lama peserta ini sebelum menyimpan yang baru
    path, err = foto_util.simpan_foto(file_obj, anggota_id)
    return path, err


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
    """Form tambah anggota dengan upload foto opsional.

    Nomor identitas dapat diisi bebas; bila kosong diisi otomatis CBP-NNN.
    Foto disimpan berbasis anggota.id yang baru dibuat, bukan nomor identitas.
    """
    data = {}
    error = None
    if request.method == "POST":
        data = _ambil_data_form()
        if not data["nama_lengkap"]:
            error = "Nama lengkap wajib diisi."
        else:
            # Nomor identitas: pakai isian pengguna atau buat otomatis
            nomor = data["nomor_identitas"] or anggota.get_next_nomor_identitas()
            data["nomor_identitas"] = nomor

            # Simpan dulu ke DB untuk mendapatkan anggota.id baru
            # Foto belum ada di tahap ini — akan diupdate sesudahnya
            try:
                anggota.create_anggota(data)
            except Exception as e:
                error = "Gagal menyimpan data: {}.".format(str(e))
            else:
                # Ambil id anggota yang baru dibuat
                item_baru = anggota.get_anggota_by_nomor_identitas_terakhir(
                    nomor, data["nama_lengkap"])
                anggota_id_baru = item_baru["id"] if item_baru else None

                # Proses foto menggunakan anggota_id yang sudah ada
                if anggota_id_baru:
                    path_foto, err_foto = _proses_foto(None, anggota_id_baru)
                    if err_foto:
                        # Data tersimpan, foto gagal — beri tahu tapi jangan rollback
                        flash("Anggota berhasil ditambahkan, tetapi foto gagal: {}".format(
                            err_foto), "warning")
                    elif path_foto:
                        anggota.update_anggota(anggota_id_baru, {"foto": path_foto})

                aktivitas.log_aktivitas(
                    session["user_id"], "tambah_anggota",
                    "Menambah anggota {}".format(data["nama_lengkap"]),
                )
                flash("Anggota {} berhasil ditambahkan.".format(data["nama_lengkap"]),
                      "success")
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
    """Form ubah data anggota.

    Nomor identitas dapat diedit. Foto berbasis anggota_id sehingga
    perubahan nomor tidak mempengaruhi foto sama sekali.
    """
    item = anggota.get_anggota_by_id(anggota_id)
    if item is None:
        abort(404)
    error = None
    data = dict(item) if request.method == "GET" else _ambil_data_form()
    if request.method == "POST":
        if not data["nama_lengkap"]:
            error = "Nama lengkap wajib diisi."
        elif not data["nomor_identitas"]:
            error = "Nomor identitas tidak boleh kosong."
        else:
            # Proses foto berbasis anggota_id — tidak peduli nomor identitas
            path_foto, err_foto = _proses_foto(item, anggota_id)
            if err_foto:
                error = err_foto
            else:
                data["foto"] = path_foto
                anggota.update_anggota(anggota_id, data)
                aktivitas.log_aktivitas(
                    session["user_id"], "ubah_anggota",
                    "Mengubah data anggota id={} nomor={}".format(
                        anggota_id, data["nomor_identitas"]),
                )
                flash("Data anggota berhasil diperbarui.", "success")
                return redirect(url_for("anggota.detail", anggota_id=anggota_id))
    return render_template("anggota/form.html", mode="edit", data=data,
                           error=error, anggota_id=anggota_id)


@bp.route("/<int:anggota_id>/hapus-foto", methods=("POST",))
@login_required
def hapus_foto(anggota_id):
    """Menghapus foto profil seorang anggota berdasarkan anggota_id."""
    item = anggota.get_anggota_by_id(anggota_id)
    if item is None:
        abort(404)
    if item["foto"]:
        foto_util.hapus_foto_peserta(anggota_id)
        anggota.update_anggota(anggota_id, {"foto": None})
        flash("Foto profil berhasil dihapus.", "success")
    return redirect(url_for("anggota.edit", anggota_id=anggota_id))


@bp.route("/<int:anggota_id>/hapus", methods=("POST",))
@login_required
def hapus(anggota_id):
    """Hapus anggota beserta foto (berbasis id), presensi, dan token QR."""
    item = anggota.get_anggota_by_id(anggota_id)
    if item is not None:
        # Hapus foto peserta ini saja — tidak mempengaruhi peserta lain
        if item["foto"]:
            foto_util.hapus_foto_peserta(anggota_id)
        anggota.delete_anggota(anggota_id)
        aktivitas.log_aktivitas(
            session["user_id"], "hapus_anggota",
            "Menghapus anggota {}".format(item["nama_lengkap"]),
        )
        flash("Anggota {} berhasil dihapus.".format(item["nama_lengkap"]),
              "success")
    return redirect(url_for("anggota.list_anggota"))
