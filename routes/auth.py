"""Blueprint autentikasi: login dan logout pengguna."""
from flask import Blueprint, redirect, render_template, request, session, url_for

from models import aktivitas, user

bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.route("/login", methods=("GET", "POST"))
def login():
    """Menampilkan form login dan memproses autentikasi pengguna."""
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        pengguna = user.get_user_by_username(username)
        if pengguna is None or not user.verify_password(pengguna, password):
            error = "Username atau password salah."
        else:
            session.clear()
            session["user_id"] = pengguna["id"]
            session["peran"] = pengguna["peran"]
            session["nama_lengkap"] = pengguna["nama_lengkap"]
            aktivitas.log_aktivitas(pengguna["id"], "login", "Pengguna masuk aplikasi")
            # Setelah login sukses, pengguna diarahkan ke halaman dashboard.
            return redirect(url_for("dashboard.index"))
    return render_template("auth/login.html", error=error)


@bp.route("/logout")
def logout():
    """Menghapus session lalu mengarahkan pengguna ke halaman login."""
    user_id = session.get("user_id")
    if user_id is not None:
        aktivitas.log_aktivitas(user_id, "logout", "Pengguna keluar aplikasi")
    session.clear()
    return redirect(url_for("auth.login"))
