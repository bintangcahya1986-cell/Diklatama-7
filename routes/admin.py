"""Blueprint admin: manajemen pengguna dan backup database SQLite."""
import os
import shutil
from datetime import datetime

from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, session, send_file, url_for)

from config import Config
from models import aktivitas, user
from utils.auth import admin_required

bp = Blueprint("admin", __name__, url_prefix="/admin")

# Jumlah user minimal agar aplikasi tidak kehilangan semua admin.
PERAN_TERSEDIA = ["admin", "panitia"]


@bp.route("/users")
@admin_required
def users():
    """Halaman manajemen pengguna: daftar user dan form tambah user."""
    return render_template("admin/users.html", daftar_user=user.get_all_users())


@bp.route("/users/tambah", methods=("POST",))
@admin_required
def users_tambah():
    """Menambah pengguna baru dengan password yang langsung di-hash."""
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    nama_lengkap = request.form.get("nama_lengkap", "").strip()
    peran = request.form.get("peran", "panitia")

    if not username or not password or not nama_lengkap:
        flash("Username, nama lengkap, dan password wajib diisi.", "error")
    elif peran not in PERAN_TERSEDIA:
        flash("Peran tidak valid.", "error")
    elif user.get_user_by_username(username) is not None:
        flash("Username sudah dipakai.", "error")
    else:
        user.create_user(username, password, nama_lengkap, peran)
        aktivitas.log_aktivitas(
            session["user_id"], "tambah_user",
            "Menambah pengguna {}".format(username),
        )
        flash("Pengguna {} berhasil ditambahkan.".format(username), "success")
    return redirect(url_for("admin.users"))


@bp.route("/users/<int:user_id>/edit", methods=("GET", "POST"))
@admin_required
def users_edit(user_id):
    """Mengubah nama, peran, dan (opsional) password seorang pengguna."""
    item = user.get_user_by_id(user_id)
    if item is None:
        abort(404)
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        nama_lengkap = request.form.get("nama_lengkap", "").strip()
        peran = request.form.get("peran", "panitia")
        password = request.form.get("password", "")
        pemilik = user.get_user_by_username(username)
        if not username or not nama_lengkap:
            error = "Username dan nama lengkap wajib diisi."
        elif peran not in PERAN_TERSEDIA:
            error = "Peran tidak valid."
        elif pemilik is not None and pemilik["id"] != user_id:
            error = "Username sudah dipakai pengguna lain."
        else:
            user.update_user(user_id, username, nama_lengkap, peran,
                             password=password or None)
            if session.get("user_id") == user_id:
                # Sinkronkan session bila admin mengubah akunnya sendiri.
                session["peran"] = peran
                session["nama_lengkap"] = nama_lengkap
            aktivitas.log_aktivitas(
                session["user_id"], "ubah_user",
                "Mengubah pengguna {}".format(username),
            )
            flash("Data pengguna berhasil diperbarui.", "success")
            return redirect(url_for("admin.users"))
    return render_template("admin/user_form.html", item=item, error=error,
                           peran_tersedia=PERAN_TERSEDIA)


@bp.route("/users/<int:user_id>/hapus", methods=("POST",))
@admin_required
def users_hapus(user_id):
    """Menghapus pengguna; akun sendiri tidak boleh dihapus."""
    item = user.get_user_by_id(user_id)
    if item is None:
        abort(404)
    if user_id == session.get("user_id"):
        flash("Anda tidak dapat menghapus akun yang sedang dipakai.", "error")
    elif len(user.get_all_users()) <= 1:
        flash("Minimal satu pengguna harus tersisa.", "error")
    else:
        user.delete_user(user_id)
        aktivitas.log_aktivitas(
            session["user_id"], "hapus_user",
            "Menghapus pengguna {}".format(item["username"]),
        )
        flash("Pengguna {} berhasil dihapus.".format(item["username"]), "success")
    return redirect(url_for("admin.users"))


@bp.route("/backup")
@admin_required
def backup():
    """Halaman backup: daftar salinan database dan tombol buat backup baru."""
    folder = Config.BACKUP_FOLDER
    daftar = []
    if os.path.isdir(folder):
        for nama in sorted(os.listdir(folder), reverse=True):
            if nama.endswith(".db"):
                path = os.path.join(folder, nama)
                daftar.append({
                    "nama": nama,
                    "ukuran_kb": round(os.path.getsize(path) / 1024, 1),
                    "waktu": datetime.fromtimestamp(os.path.getmtime(path)),
                })
    return render_template("admin/backup.html", daftar_backup=daftar)


@bp.route("/backup/buat", methods=("POST",))
@admin_required
def backup_buat():
    """Menyalin database SQLite ke folder backups/ dengan nama bertimestamp."""
    folder = Config.BACKUP_FOLDER
    os.makedirs(folder, exist_ok=True)
    nama = "sip_cbp_{}.db".format(datetime.now().strftime("%Y%m%d_%H%M%S"))
    shutil.copy2(Config.DATABASE, os.path.join(folder, nama))
    aktivitas.log_aktivitas(
        session["user_id"], "backup_db",
        "Membuat backup database {}".format(nama),
    )
    flash("Backup {} berhasil dibuat.".format(nama), "success")
    return redirect(url_for("admin.backup"))


@bp.route("/backup/unduh/<nama>")
@admin_required
def backup_unduh(nama):
    """Mengunduh satu berkas backup; nama divalidasi agar bebas path traversal."""
    if "/" in nama or "\\" in nama or ".." in nama or not nama.endswith(".db"):
        abort(400)
    folder = Config.BACKUP_FOLDER
    path = os.path.join(folder, nama)
    if not os.path.isfile(path):
        abort(404)
    return send_file(path, as_attachment=True, download_name=nama)
