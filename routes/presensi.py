"""Blueprint presensi: pemindaian QR per materi dan pencatatan manual."""
from flask import (Blueprint, flash, jsonify, redirect, render_template,
                   request, session, url_for)

from models import (aktivitas, anggota, kegiatan, materi,
                    presensi)
from utils import qr
from utils.auth import login_required

bp = Blueprint("presensi", __name__, url_prefix="/presensi")


@bp.route("/scan")
@login_required
def scan():
    """Halaman pemindaian QR dengan pilihan kegiatan dan materi berjalan."""
    daftar = kegiatan.get_kegiatan_berlangsung()
    peta_materi = {
        str(item["id"]): [dict(baris) for baris in
                          materi.get_materi_by_kegiatan(item["id"])]
        for item in daftar
    }
    return render_template("presensi/scan.html", daftar_kegiatan=daftar,
                           peta_materi=peta_materi)


@bp.route("/materi/<int:kegiatan_id>")
@login_required
def materi_json(kegiatan_id):
    """Mengembalikan daftar materi satu kegiatan sebagai JSON untuk halaman scan."""
    daftar = [
        {"id": baris["id"], "nama_materi": baris["nama_materi"],
         "nama_pemateri": baris["nama_pemateri"] or "",
         "jam_mulai": baris["jam_mulai"] or "",
         "jam_selesai": baris["jam_selesai"] or ""}
        for baris in materi.get_materi_by_kegiatan(kegiatan_id)
    ]
    return jsonify(daftar)


def _materi_valid(materi_id, kegiatan_id):
    """Memastikan materi ada dan benar-benar milik kegiatan terpilih."""
    if materi_id in (None, "", "None"):
        return None
    item = materi.get_materi_by_id(int(materi_id))
    if item is None or item["kegiatan_id"] != kegiatan_id:
        return None
    return item


@bp.route("/proses", methods=("POST",))
@login_required
def proses():
    """Endpoint validasi token QR dan pencatatan hadir pada materi terpilih.

    Token QR ID Card bersifat permanen; panitia hanya memilih kegiatan dan
    materi lalu memindai ulang kartu yang sama pada setiap pergantian sesi.
    """
    data = request.get_json(silent=True) or request.form
    token = (data.get("token") or "").strip()
    kegiatan_id = data.get("kegiatan_id")
    materi_id = data.get("materi_id")

    hasil = {"sukses": False, "status": "gagal", "pesan": ""}

    peserta = qr.resolve_token(token)
    if peserta is None:
        hasil["pesan"] = "Token QR tidak dikenal atau sudah nonaktif."
        return jsonify(hasil), 400

    try:
        kegiatan_id = int(kegiatan_id)
    except (TypeError, ValueError):
        hasil["pesan"] = "Pilih kegiatan yang sedang berlangsung terlebih dahulu."
        return jsonify(hasil), 400

    item = kegiatan.get_kegiatan_by_id(kegiatan_id)
    if item is None or item["status"] != "berlangsung":
        hasil["pesan"] = "Kegiatan tidak ditemukan atau tidak sedang berlangsung."
        return jsonify(hasil), 400

    sesi = None
    if materi_id not in (None, "", "None"):
        try:
            sesi = _materi_valid(materi_id, kegiatan_id)
        except (TypeError, ValueError):
            sesi = None
        if sesi is None:
            hasil["pesan"] = "Materi tidak ditemukan pada kegiatan terpilih."
            return jsonify(hasil), 400

    if presensi.cek_presensi_ganda(kegiatan_id, peserta["id"],
                                   materi_id=sesi["id"] if sesi else None):
        hasil["status"] = "ganda"
        hasil["pesan"] = "{} sudah tercatat pada {}.".format(
            peserta["nama_lengkap"],
            sesi["nama_materi"] if sesi else "kegiatan ini")
        return jsonify(hasil), 200

    tersimpan = presensi.catat_presensi(
        kegiatan_id, peserta["id"], materi_id=sesi["id"] if sesi else None,
        status_kehadiran="hadir", metode="qr",
        dicatat_oleh=session.get("user_id"))
    if not tersimpan:
        hasil["status"] = "ganda"
        hasil["pesan"] = "{} sudah tercatat pada sesi ini.".format(
            peserta["nama_lengkap"])
        return jsonify(hasil), 200

    aktivitas.log_aktivitas(
        session["user_id"], "presensi_qr",
        "Presensi QR {} pada {}".format(
            peserta["nomor_identitas"],
            sesi["nama_materi"] if sesi else item["nama_kegiatan"]),
    )
    hasil["sukses"] = True
    hasil["status"] = "tercatat"
    hasil["pesan"] = "Presensi {} berhasil dicatat{}.".format(
        peserta["nama_lengkap"],
        " pada materi " + sesi["nama_materi"] if sesi else "")
    return jsonify(hasil), 200


@bp.route("/manual", methods=("GET", "POST"))
@login_required
def manual():
    """Form presensi manual: kegiatan, materi, peserta, dan status kehadiran."""
    daftar_kegiatan = kegiatan.get_all_kegiatan()
    daftar_anggota = anggota.get_all_anggota()
    kata_kunci = request.args.get("cari", "").strip()
    pilihan_anggota = (anggota.search_anggota(kata_kunci) if kata_kunci
                       else daftar_anggota)

    if request.method == "POST":
        error = None
        try:
            kegiatan_id = int(request.form.get("kegiatan_id", ""))
            anggota_id = int(request.form.get("anggota_id", ""))
        except ValueError:
            kegiatan_id = anggota_id = None
        materi_id = request.form.get("materi_id", "")
        status = request.form.get("status_kehadiran", "hadir")
        sesi = None
        item_kegiatan = kegiatan.get_kegiatan_by_id(kegiatan_id) \
            if kegiatan_id else None
        item_anggota = anggota.get_anggota_by_id(anggota_id) \
            if anggota_id else None
        if item_kegiatan is None or item_anggota is None:
            error = "Kegiatan dan peserta wajib dipilih."
        elif status not in presensi.STATUS_KEHADIRAN:
            error = "Status kehadiran tidak valid."
        else:
            if materi_id:
                sesi = _materi_valid(materi_id, kegiatan_id)
                if sesi is None:
                    error = "Materi tidak ditemukan pada kegiatan terpilih."
            if error is None:
                if presensi.cek_presensi_ganda(
                        kegiatan_id, anggota_id,
                        materi_id=sesi["id"] if sesi else None):
                    error = "{} sudah tercatat pada {}.".format(
                        item_anggota["nama_lengkap"],
                        sesi["nama_materi"] if sesi else "kegiatan ini")
                else:
                    presensi.catat_presensi(
                        kegiatan_id, anggota_id,
                        materi_id=sesi["id"] if sesi else None,
                        status_kehadiran=status, metode="manual",
                        dicatat_oleh=session.get("user_id"))
                    aktivitas.log_aktivitas(
                        session["user_id"], "presensi_manual",
                        "Presensi manual {} ({}) pada {}".format(
                            item_anggota["nomor_identitas"], status,
                            sesi["nama_materi"] if sesi
                            else item_kegiatan["nama_kegiatan"]),
                    )
                    flash("Presensi manual {} ({}) berhasil dicatat.".format(
                        item_anggota["nama_lengkap"], status), "success")
                    return redirect(url_for("presensi.manual"))

        return render_template("presensi/manual.html",
                               daftar_kegiatan=daftar_kegiatan,
                               daftar_anggota=pilihan_anggota,
                               daftar_materi=materi.get_semua_materi_lengkap(),
                               kata_kunci=kata_kunci, error=error,
                               status_tersedia=presensi.STATUS_KEHADIRAN)

    return render_template("presensi/manual.html",
                           daftar_kegiatan=daftar_kegiatan,
                           daftar_anggota=pilihan_anggota,
                           daftar_materi=materi.get_semua_materi_lengkap(),
                           kata_kunci=kata_kunci, error=None,
                           status_tersedia=presensi.STATUS_KEHADIRAN)
