"""Blueprint admin: manajemen pengguna dan backup database (render tahap struktur)."""
from flask import Blueprint, render_template

from utils.auth import admin_required

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/users")
@admin_required
def users():
    """Halaman manajemen pengguna; tabel diisi pada tahap administrasi lanjutan."""
    return render_template("admin/users.html")


@bp.route("/backup")
@admin_required
def backup():
    """Halaman backup database; fitur diisi pada tahap administrasi lanjutan."""
    return render_template("admin/backup.html")
