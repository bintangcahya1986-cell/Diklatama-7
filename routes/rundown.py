"""Blueprint rundown: jadwal kegiatan DIKLATAMA per hari dan waktu."""
import io
import re
from datetime import datetime

from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, session, url_for, send_file)

from models import aktivitas, rundown as model
from utils.auth import login_required

bp = Blueprint("rundown", __name__, url_prefix="/rundown")

# Nama hari Indonesia
_NAMA_HARI = {
    "Monday": "Senin", "Tuesday": "Selasa", "Wednesday": "Rabu",
    "Thursday": "Kamis", "Friday": "Jumat", "Saturday": "Sabtu",
    "Sunday": "Minggu",
}


def _nama_hari(tgl_str):
    """Mengembalikan nama hari Indonesia dari string YYYY-MM-DD."""
    try:
        dt = datetime.strptime(str(tgl_str), "%Y-%m-%d")
        return _NAMA_HARI.get(dt.strftime("%A"), dt.strftime("%A"))
    except ValueError:
        return ""


def _format_tgl(tgl_str):
    """Format tanggal menjadi 'Senin, 29 Desember 2026'."""
    _BULAN = ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
              "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
    try:
        dt = datetime.strptime(str(tgl_str), "%Y-%m-%d")
        return "{}, {} {} {}".format(
            _nama_hari(tgl_str), dt.day, _BULAN[dt.month], dt.year)
    except ValueError:
        return str(tgl_str)


def _ambil_form():
    """Mengambil dan normalkan field rundown dari form POST."""
    return {
        "tanggal":        request.form.get("tanggal", "").strip(),
        "waktu_mulai":    request.form.get("waktu_mulai", "").strip() or None,
        "waktu_selesai":  request.form.get("waktu_selesai", "").strip() or None,
        "uraian":         request.form.get("uraian", "").strip(),
        "keterangan":     request.form.get("keterangan", "").strip() or None,
        "urutan":         int(request.form.get("urutan", "0") or "0"),
    }


@bp.route("/")
@login_required
def index():
    """Halaman utama rundown: tampilan per hari dengan tabel jadwal."""
    kelompok = model.get_rundown_per_hari()
    # Tambahkan label nama hari ke setiap kelompok.
    for grp in kelompok:
        grp["label"] = _format_tgl(grp["tanggal"])
    return render_template("rundown/index.html", kelompok=kelompok)


@bp.route("/tambah", methods=("GET", "POST"))
@login_required
def tambah():
    """Form tambah satu baris rundown."""
    error = None
    if request.method == "POST":
        f = _ambil_form()
        if not f["tanggal"] or not f["uraian"]:
            error = "Tanggal dan uraian kegiatan wajib diisi."
        else:
            model.create_rundown(
                f["tanggal"], f["uraian"],
                waktu_mulai=f["waktu_mulai"],
                waktu_selesai=f["waktu_selesai"],
                keterangan=f["keterangan"],
                urutan=f["urutan"],
                dibuat_oleh=session.get("user_id"),
            )
            aktivitas.log_aktivitas(
                session["user_id"], "tambah_rundown",
                "Menambah rundown: {}".format(f["uraian"]),
            )
            flash("Rundown berhasil ditambahkan.", "success")
            return redirect(url_for("rundown.index"))
    return render_template("rundown/form.html", mode="tambah",
                           data={}, error=error)


@bp.route("/<int:rundown_id>/edit", methods=("GET", "POST"))
@login_required
def edit(rundown_id):
    """Form ubah satu baris rundown."""
    item = model.get_rundown_by_id(rundown_id)
    if item is None:
        abort(404)
    error = None
    data = dict(item) if request.method == "GET" else _ambil_form()
    if request.method == "POST":
        if not data["tanggal"] or not data["uraian"]:
            error = "Tanggal dan uraian kegiatan wajib diisi."
        else:
            model.update_rundown(
                rundown_id, data["tanggal"], data["uraian"],
                waktu_mulai=data["waktu_mulai"],
                waktu_selesai=data["waktu_selesai"],
                keterangan=data["keterangan"],
                urutan=data["urutan"],
            )
            aktivitas.log_aktivitas(
                session["user_id"], "ubah_rundown",
                "Mengubah rundown id {}".format(rundown_id),
            )
            flash("Rundown berhasil diperbarui.", "success")
            return redirect(url_for("rundown.index"))
    return render_template("rundown/form.html", mode="edit",
                           data=data, rundown_id=rundown_id, error=error)


@bp.route("/<int:rundown_id>/hapus", methods=("POST",))
@login_required
def hapus(rundown_id):
    """Hapus satu baris rundown."""
    item = model.get_rundown_by_id(rundown_id)
    if item is not None:
        model.delete_rundown(rundown_id)
        aktivitas.log_aktivitas(
            session["user_id"], "hapus_rundown",
            "Menghapus rundown: {}".format(item["uraian"]),
        )
        flash("Baris rundown berhasil dihapus.", "success")
    return redirect(url_for("rundown.index"))


# ── Ekspor ke Excel ────────────────────────────────────────
@bp.route("/ekspor/excel")
@login_required
def ekspor_excel():
    """Ekspor seluruh rundown ke file Excel."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        flash("openpyxl belum terpasang.", "error")
        return redirect(url_for("rundown.index"))

    wb = Workbook()
    ws = wb.active
    ws.title = "Rundown"

    _garis = Side(style="thin", color="B7BFC9")
    _border = Border(left=_garis, right=_garis, top=_garis, bottom=_garis)
    _kepala_font = Font(bold=True, color="FFFFFF")
    _kepala_fill = PatternFill("solid", fgColor="1B6B2C")
    _hari_font   = Font(bold=True, color="FFFFFF")
    _hari_fill   = PatternFill("solid", fgColor="144F20")

    # Judul
    ws["A1"] = "Rundown DIKLATAMA VII CBP-KPP DKAC Sugio"
    ws["A1"].font = Font(bold=True, size=14, color="0A2A10")
    ws["A2"] = "Dicetak: {}".format(
        datetime.now().strftime("%d-%m-%Y %H:%M"))
    ws["A2"].font = Font(size=10, italic=True, color="666666")
    ws.merge_cells("A1:E1")
    ws.merge_cells("A2:E2")
    ws.append([])

    kepala = ["No", "Hari/Tanggal", "Waktu", "Uraian Kegiatan", "Keterangan"]
    ws.append(kepala)
    for i, judul in enumerate(kepala, start=1):
        sel = ws.cell(row=4, column=i, value=judul)
        sel.font = _kepala_font
        sel.fill = _kepala_fill
        sel.border = _border
        sel.alignment = Alignment(horizontal="center", vertical="center")
    ws.freeze_panes = "A5"

    baris_row = 5
    nomor = 1
    for grp in model.get_rundown_per_hari():
        label = _format_tgl(grp["tanggal"])
        ws.merge_cells("A{}:E{}".format(baris_row, baris_row))
        sel = ws.cell(row=baris_row, column=1, value=label)
        sel.font = _hari_font
        sel.fill = _hari_fill
        sel.border = _border
        baris_row += 1

        for brs in grp["baris"]:
            jam = ""
            if brs["waktu_mulai"]:
                jam = brs["waktu_mulai"]
                if brs["waktu_selesai"]:
                    jam += "–" + brs["waktu_selesai"]
            vals = [nomor, label, jam, brs["uraian"], brs["keterangan"] or ""]
            for ci, v in enumerate(vals, start=1):
                sel = ws.cell(row=baris_row, column=ci, value=v)
                sel.border = _border
                sel.alignment = Alignment(vertical="center",
                                          wrap_text=(ci == 4))
            baris_row += 1
            nomor += 1

    # Lebar kolom
    lebar = [6, 24, 18, 50, 20]
    for ci, l in enumerate(lebar, start=1):
        ws.column_dimensions[get_column_letter(ci)].width = l

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(buf, as_attachment=True, mimetype=(
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
        download_name="Rundown_DIKLATAMA_VII.xlsx")
