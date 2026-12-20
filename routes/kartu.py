"""Blueprint kartu: QR code anggota dan cetak ID Card permanen."""
from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, session, url_for)

from models import aktivitas, anggota, qr_token
from utils.auth import login_required
from utils import qr

bp = Blueprint("kartu", __name__, url_prefix="/kartu")


def _pastikan_token(anggota_id):
    """Mengambil token aktif anggota; menerbitkan baru bila belum ada."""
    token = qr_token.get_token_aktif_by_anggota(anggota_id)
    if token is None:
        nilai = qr.issue_token(anggota_id, diterbitkan_oleh=session.get("user_id"))
        token = qr_token.get_token_aktif_by_anggota(anggota_id) or {"token": nilai}
    return token


@bp.route("/<int:anggota_id>/qr")
@login_required
def qr_view(anggota_id):
    """Halaman QR Code anggota: gambar, unduh, dan terbitkan ulang token."""
    item = anggota.get_anggota_by_id(anggota_id)
    if item is None:
        abort(404)
    token = _pastikan_token(anggota_id)
    return render_template("kartu/qr.html", anggota=item, token=token)


@bp.route("/<int:anggota_id>/qr.png")
@login_required
def qr_png(anggota_id):
    """Gambar QR Code (PNG) milik anggota, siap dipakai di ID Card."""
    _pastikan_token(anggota_id)
    token = qr_token.get_token_aktif_by_anggota(anggota_id)
    return qr.render_qr_png(token["token"])


@bp.route("/<int:anggota_id>/id-card")
@login_required
def id_card(anggota_id):
    """Pratinjau ID Card anggota: foto + QR Code + background dari settings."""
    item = anggota.get_anggota_by_id(anggota_id)
    if item is None:
        abort(404)
    _pastikan_token(anggota_id)
    from models.settings import get_bg_idcard
    bg = get_bg_idcard()
    return render_template("kartu/id_card.html", anggota=item, bg_idcard=bg)


@bp.route("/<int:anggota_id>/terbitkan-ulang", methods=("POST",))
@login_required
def terbitkan_ulang(anggota_id):
    """Menerbitkan token baru; token lama dinonaktifkan (kartu hilang)."""
    item = anggota.get_anggota_by_id(anggota_id)
    if item is None:
        abort(404)
    qr.issue_token(anggota_id, diterbitkan_oleh=session.get("user_id"))
    aktivitas.log_aktivitas(
        session["user_id"], "terbitkan_ulang_qr",
        "Menerbitkan ulang token QR anggota {}".format(item["nomor_identitas"]),
    )
    flash("Token QR baru berhasil diterbitkan; kartu lama tidak berlaku.", "success")
    return redirect(url_for("kartu.qr_view", anggota_id=anggota_id))
