"""Blueprint kartu: QR code anggota dan cetak ID Card permanen."""
from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, send_file, session, url_for)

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


@bp.route("/<int:anggota_id>/png")
@login_required
def unduh_png(anggota_id):
    """Menghasilkan dan mengunduh Kartu Peserta sebagai PNG B2 portrait."""
    item = anggota.get_anggota_by_id(anggota_id)
    if item is None:
        abort(404)

    token = qr_token.get_token_aktif_by_anggota(anggota_id)
    if token is None:
        nilai = qr.issue_token(anggota_id, diterbitkan_oleh=session.get("user_id"))
        token = qr_token.get_token_aktif_by_anggota(anggota_id) or {"token": nilai}

    from models.settings import get_bg_idcard
    from utils.pdf_idcard import buat_png_idcard

    png_buf = buat_png_idcard(
        item,
        token_nilai=token["token"],
        path_foto=item["foto"],
        path_background=get_bg_idcard(),
    )

    aktivitas.log_aktivitas(
        session["user_id"], "unduh_png_idcard",
        "Mengunduh PNG Kartu Peserta {}".format(item["nomor_identitas"]),
    )

    nama_file = "KartuPeserta_{}.png".format(item["nomor_identitas"])
    return send_file(
        png_buf,
        mimetype="image/png",
        as_attachment=True,
        download_name=nama_file,
    )


@bp.route("/<int:anggota_id>/pdf")
@login_required
def unduh_pdf(anggota_id):
    """Menghasilkan dan mengunduh ID Card sebagai PDF B2 portrait.

    Token QR tidak diperbarui — menggunakan token aktif yang sudah ada.
    Data anggota diambil dari database pada saat request sehingga selalu terkini.
    """
    item = anggota.get_anggota_by_id(anggota_id)
    if item is None:
        abort(404)

    # Ambil token aktif; terbitkan baru hanya bila belum ada (tidak mengubah yang ada)
    token = qr_token.get_token_aktif_by_anggota(anggota_id)
    if token is None:
        nilai = qr.issue_token(anggota_id, diterbitkan_oleh=session.get("user_id"))
        token = qr_token.get_token_aktif_by_anggota(anggota_id) or {"token": nilai}

    from models.settings import get_bg_idcard
    from utils.pdf_idcard import buat_pdf_idcard

    pdf_buf = buat_pdf_idcard(
        item,
        token_nilai=token["token"],
        path_foto=item["foto"],
        path_background=get_bg_idcard(),
    )

    aktivitas.log_aktivitas(
        session["user_id"], "unduh_pdf_idcard",
        "Mengunduh PDF ID Card {}".format(item["nomor_identitas"]),
    )

    nama_file = "KartuPeserta_{}.pdf".format(item["nomor_identitas"])
    return send_file(
        pdf_buf,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=nama_file,
    )
