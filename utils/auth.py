"""Proteksi halaman berbasis session Flask.

Menyediakan decorator login_required (semua pengguna yang sudah login),
admin_required, dan panitia_required untuk membatasi halaman menurut peran.
Session menyimpan user_id dan peran pengguna yang login.
"""
from functools import wraps

from flask import redirect, session, url_for


def login_required(view):
    """Menolak akses bila pengguna belum login."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    """Menolak akses bila pengguna bukan admin."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect(url_for("auth.login"))
        if session.get("peran") != "admin":
            return redirect(url_for("dashboard.index"))
        return view(*args, **kwargs)
    return wrapped


def panitia_required(view):
    """Mengizinkan admin maupun panitia yang sudah login."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect(url_for("auth.login"))
        if session.get("peran") not in ("admin", "panitia"):
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped
