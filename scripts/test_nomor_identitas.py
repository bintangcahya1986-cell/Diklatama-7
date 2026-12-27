"""Uji fitur nomor identitas bebas-duplikat SIP-CBP KPP.

Skenario yang diuji:
  1. Dua peserta boleh memiliki nomor identitas sama.
  2. Nomor identitas dapat diedit.
  3. Mengedit nomor tidak mengubah anggota.id.
  4. Token QR tetap terkait anggota.id, tidak berubah saat nomor diedit.
  5. Foto dua peserta tidak saling menimpa walau nomor sama.
  6. Menghapus foto peserta A tidak menghapus foto peserta B.
  7. Presensi tercatat pada peserta yang benar (by anggota_id).
  8. Migrasi hapus UNIQUE aman dijalankan berulang (idempoten).
  9. Data lama tetap utuh setelah migrasi.
"""
import io
import os
import sqlite3
import struct
import sys
import tempfile
import zlib

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE)

import config  # noqa: E402

FOLDER = tempfile.mkdtemp(prefix="sip_nomor_")
config.Config.DATABASE     = os.path.join(FOLDER, "uji.db")
config.Config.BACKUP_FOLDER = os.path.join(FOLDER, "backups")
config.Config.FOTO_FOLDER   = os.path.join(FOLDER, "foto")

from app import create_app  # noqa: E402

GAGAL = []


def cek(nama, kondisi, keterangan=""):
    status = "OK " if kondisi else "GAGAL"
    print("[{}] {} {}".format(status, nama, keterangan))
    if not kondisi:
        GAGAL.append(nama)


def _png_kecil(warna=(255, 0, 0)):
    """Buat PNG 1×1 pixel valid sebagai bytes."""
    r, g, b = warna

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    pixel = bytes([0, r, g, b])
    idat  = zlib.compress(pixel)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", idat)
            + chunk(b"IEND", b""))


def db():
    conn = sqlite3.connect(config.Config.DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def main():
    app = create_app()
    app.config["TESTING"] = True
    client = app.test_client()

    # Login sebagai admin
    client.post("/auth/login", data={"username": "admin", "password": "admin123"})

    # ── 1. Tambah dua peserta dengan nomor identitas SAMA ──────────────────
    r1 = client.post("/anggota/tambah", data={
        "nama_lengkap": "Peserta Alpha", "nomor_identitas": "SAMA-001",
        "status_keanggotaan": "aktif",
    }, follow_redirects=False)
    cek("tambah peserta A dengan nomor SAMA-001", r1.status_code == 302)

    r2 = client.post("/anggota/tambah", data={
        "nama_lengkap": "Peserta Beta", "nomor_identitas": "SAMA-001",
        "status_keanggotaan": "aktif",
    }, follow_redirects=False)
    cek("tambah peserta B dengan nomor SAMA-001 (duplikat OK)", r2.status_code == 302)

    with db() as c:
        baris = c.execute(
            "SELECT id, nomor_identitas, nama_lengkap FROM anggota "
            "WHERE nomor_identitas = 'SAMA-001' ORDER BY id"
        ).fetchall()
    cek("dua peserta nomor sama tersimpan", len(baris) == 2)
    id_a = baris[0]["id"]
    id_b = baris[1]["id"]
    cek("id internal berbeda", id_a != id_b)

    # ── 2. Edit nomor identitas peserta A ──────────────────────────────────
    r_edit = client.post("/anggota/{}/edit".format(id_a), data={
        "nama_lengkap": "Peserta Alpha", "nomor_identitas": "BARU-999",
        "status_keanggotaan": "aktif",
    }, follow_redirects=False)
    cek("edit nomor identitas peserta A berhasil", r_edit.status_code == 302)

    with db() as c:
        baris_a = c.execute("SELECT * FROM anggota WHERE id = ?", (id_a,)).fetchone()
        baris_b = c.execute("SELECT * FROM anggota WHERE id = ?", (id_b,)).fetchone()
    cek("nomor peserta A berubah ke BARU-999", baris_a["nomor_identitas"] == "BARU-999")
    cek("id peserta A tidak berubah", baris_a["id"] == id_a)
    cek("nomor peserta B tetap SAMA-001", baris_b["nomor_identitas"] == "SAMA-001")

    # ── 3. Token QR tidak berubah saat nomor diedit ────────────────────────
    # Buat token QR untuk peserta A
    client.get("/kartu/{}/qr.png".format(id_a))
    with db() as c:
        tok_a_sblm = c.execute(
            "SELECT token FROM qr_tokens WHERE anggota_id = ? AND status = 'aktif'",
            (id_a,)).fetchone()
    cek("token QR peserta A ada", tok_a_sblm is not None)

    # Edit nomor lagi
    client.post("/anggota/{}/edit".format(id_a), data={
        "nama_lengkap": "Peserta Alpha", "nomor_identitas": "LAGI-888",
        "status_keanggotaan": "aktif",
    }, follow_redirects=False)

    with db() as c:
        tok_a_sesudah = c.execute(
            "SELECT token FROM qr_tokens WHERE anggota_id = ? AND status = 'aktif'",
            (id_a,)).fetchone()
    cek("token QR peserta A tidak berubah setelah edit nomor",
        tok_a_sblm and tok_a_sesudah and
        tok_a_sblm["token"] == tok_a_sesudah["token"])

    # ── 4. Foto dua peserta tidak saling menimpa ───────────────────────────
    png_a = _png_kecil((255, 0, 0))   # merah untuk peserta A
    png_b = _png_kecil((0, 0, 255))   # biru untuk peserta B

    client.post("/anggota/{}/edit".format(id_a),
                data={"nama_lengkap": "Peserta Alpha",
                      "nomor_identitas": "LAGI-888",
                      "status_keanggotaan": "aktif",
                      "foto": (io.BytesIO(png_a), "foto_a.png")},
                content_type="multipart/form-data", follow_redirects=False)

    client.post("/anggota/{}/edit".format(id_b),
                data={"nama_lengkap": "Peserta Beta",
                      "nomor_identitas": "SAMA-001",
                      "status_keanggotaan": "aktif",
                      "foto": (io.BytesIO(png_b), "foto_b.png")},
                content_type="multipart/form-data", follow_redirects=False)

    with db() as c:
        path_a = c.execute("SELECT foto FROM anggota WHERE id = ?", (id_a,)).fetchone()["foto"]
        path_b = c.execute("SELECT foto FROM anggota WHERE id = ?", (id_b,)).fetchone()["foto"]

    cek("foto peserta A tersimpan", path_a is not None)
    cek("foto peserta B tersimpan", path_b is not None)
    cek("path foto A dan B berbeda", path_a != path_b,
        keterangan="A={} B={}".format(path_a, path_b))
    cek("nama file foto berbasis id (bukan nomor)",
        "foto_id{}".format(id_a) in (path_a or "") and
        "foto_id{}".format(id_b) in (path_b or ""))

    # Verifikasi file fisik
    disk_a = os.path.join(config.Config.FOTO_FOLDER, os.path.basename(path_a or ""))
    disk_b = os.path.join(config.Config.FOTO_FOLDER, os.path.basename(path_b or ""))
    cek("file foto A ada di disk", os.path.isfile(disk_a))
    cek("file foto B ada di disk", os.path.isfile(disk_b))

    # Verifikasi isi berbeda (merah vs biru)
    if os.path.isfile(disk_a) and os.path.isfile(disk_b):
        cek("isi file foto A dan B berbeda (tidak tertukar)",
            open(disk_a, "rb").read() != open(disk_b, "rb").read())

    # ── 5. Hapus foto peserta A tidak menghapus foto peserta B ────────────
    client.post("/anggota/{}/hapus-foto".format(id_a), follow_redirects=False)

    with db() as c:
        path_a_sesudah = c.execute(
            "SELECT foto FROM anggota WHERE id = ?", (id_a,)).fetchone()["foto"]
        path_b_sesudah = c.execute(
            "SELECT foto FROM anggota WHERE id = ?", (id_b,)).fetchone()["foto"]

    cek("foto peserta A terhapus dari DB", path_a_sesudah is None)
    cek("foto peserta B tetap ada setelah hapus foto A", path_b_sesudah is not None)
    cek("file fisik foto B masih ada di disk", os.path.isfile(disk_b))

    # ── 6. Presensi tercatat pada peserta yang benar (by anggota_id) ──────
    client.post("/kegiatan/tambah", data={
        "nama_kegiatan": "Kegiatan Uji", "tanggal_kegiatan": "2026-01-01",
        "status": "berlangsung",
    }, follow_redirects=False)

    with db() as c:
        kg_id = c.execute(
            "SELECT id FROM kegiatan WHERE nama_kegiatan = 'Kegiatan Uji'"
        ).fetchone()["id"]

    # Pastikan token ada untuk kedua peserta
    client.get("/kartu/{}/qr.png".format(id_b))

    with db() as c:
        tok_b = c.execute(
            "SELECT token FROM qr_tokens WHERE anggota_id = ? AND status = 'aktif'",
            (id_b,)).fetchone()

    if tok_a_sesudah and tok_b:
        # Presensi peserta A
        r_pres_a = client.post("/presensi/proses", json={
            "token": tok_a_sesudah["token"], "kegiatan_id": kg_id})
        cek("presensi peserta A tercatat",
            r_pres_a.status_code == 200 and
            r_pres_a.get_json().get("status") == "tercatat")

        # Presensi peserta B (nomor identitas sama dengan peserta A sebelumnya)
        r_pres_b = client.post("/presensi/proses", json={
            "token": tok_b["token"], "kegiatan_id": kg_id})
        cek("presensi peserta B tercatat (nomor sama, QR berbeda)",
            r_pres_b.status_code == 200 and
            r_pres_b.get_json().get("status") == "tercatat")

        # Verifikasi keduanya tercatat dengan anggota_id masing-masing
        with db() as c:
            pres_a = c.execute(
                "SELECT anggota_id FROM presensi WHERE kegiatan_id = ? AND anggota_id = ?",
                (kg_id, id_a)).fetchone()
            pres_b = c.execute(
                "SELECT anggota_id FROM presensi WHERE kegiatan_id = ? AND anggota_id = ?",
                (kg_id, id_b)).fetchone()
        cek("presensi A terkait anggota_id peserta A", pres_a is not None)
        cek("presensi B terkait anggota_id peserta B", pres_b is not None)

    # ── 7. Migrasi hapus UNIQUE idempoten (aman dijalankan berulang) ───────
    # Jalankan init_db() lagi — migrasi seharusnya terdeteksi sudah selesai
    with app.app_context():
        from database.db import init_db
        try:
            init_db()
            cek("migrasi kedua kali tidak error", True)
        except Exception as e:
            cek("migrasi kedua kali tidak error", False, str(e))

    # Verifikasi tidak ada UNIQUE pada nomor_identitas setelah migrasi
    with db() as c:
        masih_unique = False
        for idx in c.execute("PRAGMA index_list(anggota)"):
            if idx[2]:  # unique
                info = c.execute("PRAGMA index_info({})".format(idx[1])).fetchall()
                kolom_idx = [i[2] for i in info]
                if kolom_idx == ["nomor_identitas"]:
                    masih_unique = True
    cek("UNIQUE pada nomor_identitas sudah dihapus", not masih_unique)

    # ── 8. Data lama tidak hilang setelah migrasi ─────────────────────────
    with db() as c:
        semua = c.execute("SELECT id, nomor_identitas, nama_lengkap FROM anggota").fetchall()
    id_list = [b["id"] for b in semua]
    cek("peserta A masih ada setelah migrasi ulang", id_a in id_list)
    cek("peserta B masih ada setelah migrasi ulang", id_b in id_list)

    print("")
    if GAGAL:
        print("UJI GAGAL: {}".format(", ".join(GAGAL)))
        sys.exit(1)
    print("SEMUA UJI NOMOR IDENTITAS LOLOS.")


if __name__ == "__main__":
    main()
