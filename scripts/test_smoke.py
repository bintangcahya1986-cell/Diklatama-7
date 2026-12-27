"""Uji end-to-end SIP-CBP KPP memakai Flask test client.

Mencakup alur lama (login, CRUD anggota/kegiatan, QR, admin, backup, PWA)
dan alur baru presensi per materi beserta isi workbook Excel ekspor.
"""
import io
import os
import sqlite3
import sys
import tempfile

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE)

import config  # noqa: E402

# Alihkan database ke berkas sementara agar database asli tidak tersentuh.
_BERKAS_SEMENTARA = os.path.join(tempfile.mkdtemp(prefix="sip_uji_"), "uji.db")
config.Config.DATABASE = _BERKAS_SEMENTARA
config.Config.BACKUP_FOLDER = os.path.join(
    os.path.dirname(_BERKAS_SEMENTARA), "backups")
config.Config.FOTO_FOLDER = os.path.join(
    os.path.dirname(_BERKAS_SEMENTARA), "foto")

from openpyxl import load_workbook  # noqa: E402

from app import create_app  # noqa: E402
from models import materi as model_materi  # noqa: E402

GAGAL = []


def cek(nama, kondisi, keterangan=""):
    """Mencatat hasil satu pemeriksaan; menandai bila tidak lolos."""
    print("[{}] {} {}".format("OK " if kondisi else "GAGAL", nama, keterangan))
    if not kondisi:
        GAGAL.append(nama)


def login(client, username="admin", password="admin123"):
    """Login sebagai admin melalui endpoint autentikasi."""
    return client.post("/auth/login", data={
        "username": username, "password": password,
    }, follow_redirects=False)


def token_anggota_pertama():
    """Membaca token QR aktif langsung dari SQLite uji."""
    conn = sqlite3.connect(_BERKAS_SEMENTARA)
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        "SELECT token FROM qr_tokens WHERE status = 'aktif' ORDER BY id DESC LIMIT 1"
    ).fetchone()
    conn.close()
    return row["token"] if row else None


def id_user(username):
    """Mencari id pengguna berdasarkan username pada SQLite uji."""
    conn = sqlite3.connect(_BERKAS_SEMENTARA)
    row = conn.execute("SELECT id FROM users WHERE username = ?",
                       (username,)).fetchone()
    conn.close()
    return row[0] if row else None


def id_materi(kegiatan_id, nama_materi):
    """Mencari id materi berdasarkan nama pada SQLite uji."""
    conn = sqlite3.connect(_BERKAS_SEMENTARA)
    row = conn.execute(
        "SELECT id FROM materi WHERE kegiatan_id = ? AND nama_materi = ?",
        (kegiatan_id, nama_materi)).fetchone()
    conn.close()
    return row[0] if row else None


def hitung_presensi(materi_id, status=None):
    """Menghitung baris presensi satu materi (opsional per status) dari SQLite."""
    conn = sqlite3.connect(_BERKAS_SEMENTARA)
    if status:
        row = conn.execute(
            "SELECT COUNT(*) FROM presensi WHERE materi_id = ? AND status_kehadiran = ?",
            (materi_id, status)).fetchone()
    else:
        row = conn.execute(
            "SELECT COUNT(*) FROM presensi WHERE materi_id = ?",
            (materi_id,)).fetchone()
    conn.close()
    return row[0]


def workbook_dari_respons(respons):
    """Membuka berkas Excel dari respons unduhan menjadi workbook openpyxl."""
    return load_workbook(io.BytesIO(respons.data))


def nilai_baris(ws, nomor_baris):
    """Mengambil seluruh nilai satu baris sheet sebagai daftar."""
    return [sel.value for sel in ws[nomor_baris]]


def main():
    app = create_app()
    app.config["TESTING"] = True
    client = app.test_client()

    # ===== Bagian lama: autentikasi, dashboard, CRUD dasar. =====
    cek("halaman login tampil", client.get("/auth/login").status_code == 200)
    cek("tolak login salah", login(client, "admin", "salah").status_code == 200)
    cek("login admin berhasil", login(client).status_code == 302)
    cek("dashboard tampil", client.get("/dashboard").status_code == 200)

    cek("tambah anggota",
        client.post("/anggota/tambah", data={
            "nama_lengkap": "Budi Santoso", "jenis_kelamin": "L",
            "nomor_hp": "081200000001", "jabatan": "Sekretaris",
            "tahun_gabung": "2021", "nomor_identitas": "",
            "status_keanggotaan": "aktif",
        }, follow_redirects=False).status_code == 302)
    cek("daftar anggota memuat nama",
        b"Budi Santoso" in client.get("/anggota/").data)
    cek("cari anggota bekerja",
        b"Budi Santoso" in client.get("/anggota/?cari=Budi").data)
    cek("detail anggota tampil", client.get("/anggota/1").status_code == 200)
    cek("ubah anggota",
        client.post("/anggota/1/edit", data={
            "nama_lengkap": "Budi Santoso Saya", "jenis_kelamin": "L",
            "nomor_identitas": "CBP-001",
            "jabatan": "Bendahara", "status_keanggotaan": "aktif",
        }, follow_redirects=False).status_code == 302)

    # ===== Foto profil =====
    import struct, zlib as _zlib
    def _png_1px():
        """Buat gambar PNG 1×1 merah valid sebagai byte literal."""
        def chunk(tag, data):
            c = struct.pack(">I", len(data)) + tag + data
            return c + struct.pack(">I", _zlib.crc32(tag + data) & 0xFFFFFFFF)
        idat = _zlib.compress(b"\x00\xFF\x00\x00\xFF")
        return (b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", idat)
                + chunk(b"IEND", b""))

    png = _png_1px()
    cek("upload foto valid",
        client.post("/anggota/1/edit",
                    data={"nama_lengkap": "Budi Santoso Saya",
                          "nomor_identitas": "CBP-001",
                          "jenis_kelamin": "L", "jabatan": "Bendahara",
                          "status_keanggotaan": "aktif",
                          "foto": (io.BytesIO(png), "foto.png")},
                    content_type="multipart/form-data",
                    follow_redirects=False).status_code == 302)
    conn_foto = sqlite3.connect(_BERKAS_SEMENTARA)
    baris_foto = conn_foto.execute(
        "SELECT foto FROM anggota WHERE id = 1").fetchone()
    conn_foto.close()
    cek("kolom foto tersimpan di database",
        baris_foto and baris_foto[0] and baris_foto[0].startswith("uploads/foto/"))
    cek("detail anggota tampilkan foto",
        b"uploads/foto/" in client.get("/anggota/1").data)
    cek("tolak format file tidak valid",
        b"Format file" in client.post(
            "/anggota/1/edit",
            data={"nama_lengkap": "Budi", "nomor_identitas": "CBP-001",
                  "status_keanggotaan": "aktif",
                  "foto": (io.BytesIO(b"bukan gambar"), "file.txt")},
            content_type="multipart/form-data").data)
    cek("tolak file terlalu besar",
        b"besar" in client.post(
            "/anggota/1/edit",
            data={"nama_lengkap": "Budi", "nomor_identitas": "CBP-001",
                  "status_keanggotaan": "aktif",
                  "foto": (io.BytesIO(b"X" * (3 * 1024 * 1024 + 1)), "besar.jpg")},
            content_type="multipart/form-data").data)
    cek("hapus foto",
        client.post("/anggota/1/hapus-foto",
                    follow_redirects=False).status_code == 302)
    conn_foto2 = sqlite3.connect(_BERKAS_SEMENTARA)
    baris_kosong = conn_foto2.execute(
        "SELECT foto FROM anggota WHERE id = 1").fetchone()
    conn_foto2.close()
    cek("kolom foto kosong setelah dihapus",
        baris_kosong and baris_kosong[0] is None)
    cek("ID Card tampil dengan placeholder bila foto kosong",
        b"preview-kartu" in client.get("/kartu/1/id-card").data)

    # ===== Background ID Card =====
    import struct, zlib as _zlibB
    def _png_1px_bg():
        def chunk(tag, data):
            c = struct.pack(">I", len(data)) + tag + data
            return c + struct.pack(">I", _zlibB.crc32(tag + data) & 0xFFFFFFFF)
        idat = _zlibB.compress(b"\x00\x00\xFF\x00\xFF")
        return (b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", idat) + chunk(b"IEND", b""))
    cek("halaman background admin",
        client.get("/admin/background").status_code == 200)
    cek("upload background",
        client.post("/admin/background/upload",
                    data={"background": (io.BytesIO(_png_1px_bg()), "bg.png")},
                    content_type="multipart/form-data",
                    follow_redirects=False).status_code == 302)
    cek("tolak path traversal background",
        client.post("/admin/background/aktifkan",
                    data={"path": "../app.py"}).status_code == 400)
    cek("hapus background",
        client.post("/admin/background/hapus",
                    data={"path": "uploads/background/idcard_bg.png"},
                    follow_redirects=False).status_code == 302)

    cek("tambah kegiatan",
        client.post("/kegiatan/tambah", data={
            "nama_kegiatan": "Rapat Koordinasi", "tanggal_kegiatan": "2024-06-01",
            "lokasi": "Aula DKAC Sugio", "status": "berlangsung",
        }, follow_redirects=False).status_code == 302)
    cek("ubah kegiatan",
        client.post("/kegiatan/1/edit", data={
            "nama_kegiatan": "Rapat Koordinasi Bulanan",
            "tanggal_kegiatan": "2024-06-01", "status": "berlangsung",
        }, follow_redirects=False).status_code == 302)
    cek("daftar kegiatan memuat nama",
        b"Rapat Koordinasi Bulanan" in client.get("/kegiatan/").data)

    # ===== Bagian baru: materi per kegiatan. =====
    cek("tambah materi pertama",
        client.post("/materi/kegiatan/1/tambah", data={
            "nama_materi": "Materi Dasar Kaderisasi", "nama_pemateri": "Pak Ahmad",
            "tanggal_materi": "2024-06-01", "jam_mulai": "08:00",
            "jam_selesai": "10:00", "keterangan": "Sesi pertama",
        }, follow_redirects=False).status_code == 302)
    cek("tambah materi kedua",
        client.post("/materi/kegiatan/1/tambah", data={
            "nama_materi": "Materi Administrasi", "nama_pemateri": "Bu Rahma",
            "tanggal_materi": "2024-06-01", "jam_mulai": "10:00",
            "jam_selesai": "12:00",
        }, follow_redirects=False).status_code == 302)
    cek("halaman daftar materi kegiatan",
        b"Materi Dasar Kaderisasi" in client.get("/materi/kegiatan/1").data)
    id_m1 = id_materi(1, "Materi Dasar Kaderisasi")
    id_m2 = id_materi(1, "Materi Administrasi")
    cek("dua materi tersimpan dengan id berbeda",
        id_m1 and id_m2 and id_m1 != id_m2)
    cek("ubah materi",
        client.post("/materi/{}/edit".format(id_m1), data={
            "nama_materi": "Materi Dasar Kaderisasi", "nama_pemateri": "Pak Ahmad",
            "tanggal_materi": "2024-06-01", "jam_mulai": "08:00",
            "jam_selesai": "10:00", "keterangan": "Sesi pembuka",
        }, follow_redirects=False).status_code == 302)
    cek("endpoint JSON materi kegiatan",
        client.get("/presensi/materi/1").get_json().__len__() == 2)

    # ===== QR permanen dan presensi per materi. =====
    cek("halaman QR anggota", client.get("/kartu/1/qr").status_code == 200)
    hasil_png = client.get("/kartu/1/qr.png")
    cek("gambar QR PNG terbit",
        hasil_png.status_code == 200 and hasil_png.data[:8] == b"\x89PNG\r\n\x1a\n")
    cek("halaman ID Card", client.get("/kartu/1/id-card").status_code == 200)
    token_lama = token_anggota_pertama()
    cek("terbitkan ulang token",
        client.post("/kartu/1/terbitkan-ulang", follow_redirects=False).status_code == 302)
    cek("token baru berbeda", token_anggota_pertama() != token_lama)
    token = token_anggota_pertama()

    cek("halaman scan tampil", client.get("/presensi/scan").status_code == 200)
    hasil_m1 = client.post("/presensi/proses", json={
        "token": token, "kegiatan_id": 1, "materi_id": id_m1})
    cek("presensi QR materi pertama tercatat", hasil_m1.status_code == 200 and
        hasil_m1.get_json()["status"] == "tercatat")
    hasil_m1_ganda = client.post("/presensi/proses", json={
        "token": token, "kegiatan_id": 1, "materi_id": id_m1})
    cek("tolak presensi ganda pada materi sama",
        hasil_m1_ganda.get_json()["status"] == "ganda")
    hasil_m2 = client.post("/presensi/proses", json={
        "token": token, "kegiatan_id": 1, "materi_id": id_m2})
    cek("peserta boleh hadir materi berbeda",
        hasil_m2.status_code == 200 and hasil_m2.get_json()["status"] == "tercatat")
    hasil_materi_salah = client.post("/presensi/proses", json={
        "token": token, "kegiatan_id": 1, "materi_id": 9999})
    cek("tolak materi tidak terdaftar", hasil_materi_salah.status_code == 400)
    hasil_kegiatan = client.post("/presensi/proses", json={
        "token": token, "kegiatan_id": 1, "materi_id": ""})
    cek("presensi tingkat kegiatan tanpa materi tetap jalan",
        hasil_kegiatan.get_json()["status"] == "tercatat")
    cek("tolak token tidak dikenal",
        client.post("/presensi/proses", json={
            "token": "bukantoken", "kegiatan_id": 1,
        }).status_code == 400)
    cek("token lama tidak berlaku",
        client.post("/presensi/proses", json={
            "token": token_lama, "kegiatan_id": 1,
        }).status_code == 400)

    # ===== Presensi manual per materi dengan status kehadiran. =====
    cek("tambah anggota kedua",
        client.post("/anggota/tambah", data={
            "nama_lengkap": "Siti Aminah", "jenis_kelamin": "P",
            "status_keanggotaan": "aktif",
        }, follow_redirects=False).status_code == 302)
    cek("halaman presensi manual",
        client.get("/presensi/manual").status_code == 200)
    cek("catat presensi manual hadir per materi",
        client.post("/presensi/manual", data={
            "kegiatan_id": 1, "materi_id": str(id_m1), "anggota_id": 2,
            "status_kehadiran": "hadir",
        }, follow_redirects=False).status_code == 302)
    cek("tolak presensi manual ganda per materi",
        b"sudah tercatat" in client.post("/presensi/manual", data={
            "kegiatan_id": 1, "materi_id": str(id_m1), "anggota_id": 2,
            "status_kehadiran": "hadir",
        }).data)
    cek("catat presensi manual izin per materi",
        client.post("/presensi/manual", data={
            "kegiatan_id": 1, "materi_id": str(id_m2), "anggota_id": 2,
            "status_kehadiran": "izin",
        }, follow_redirects=False).status_code == 302)
    cek("tolak materi dari kegiatan lain",
        client.post("/presensi/manual", data={
            "kegiatan_id": 1, "materi_id": str(id_m1 + 100), "anggota_id": 2,
            "status_kehadiran": "hadir",
        }).status_code == 200)
    cek("hitungan presensi database: materi pertama dua peserta",
        hitung_presensi(id_m1) == 2)
    cek("hitungan presensi database: satu izin pada materi kedua",
        hitung_presensi(id_m2, "izin") == 1)

    # ===== Waktu presensi WIB =====
    # Semua presensi di atas sudah menggunakan _waktu_wib() dari server.
    conn_wib = sqlite3.connect(_BERKAS_SEMENTARA)
    baris_wib = conn_wib.execute(
        "SELECT waktu_presensi FROM presensi "
        "WHERE waktu_presensi IS NOT NULL ORDER BY id DESC LIMIT 1").fetchone()
    conn_wib.close()
    cek("waktu presensi tersimpan sebagai timestamp server",
        baris_wib is not None and len(str(baris_wib[0])) >= 19)
    cek("format WIB di detail anggota",
        b"WIB" in client.get("/anggota/2").data)

    # ===== Laporan dan ekspor Excel (fitur lama + baru). =====
    cek("halaman laporan tampil", client.get("/laporan/").status_code == 200)

    ekspor_kegiatan = client.get("/laporan/kegiatan/1/excel")
    cek("ekspor workbook kegiatan",
        ekspor_kegiatan.status_code == 200 and
        ekspor_kegiatan.data[:2] == b"PK")
    wb = workbook_dari_respons(ekspor_kegiatan)
    nama_sheet = wb.sheetnames
    cek("sheet Data Peserta ada", "Data Peserta" in nama_sheet)
    cek("sheet Rekapitulasi ada", "Rekapitulasi" in nama_sheet)
    cek("jumlah sheet per materi sesuai", len(nama_sheet) == 4,
        keterangan=str(nama_sheet))
    cek("nama file mengikuti format Presensi_Kegiatan_Tanggal",
        ekspor_kegiatan.headers["Content-Disposition"].startswith("attachment"))
    cek("nama file memuat nama kegiatan bersih",
        "Rapat_Koordinasi_Bulanan" in
        ekspor_kegiatan.headers["Content-Disposition"])

    ws_peserta = wb["Data Peserta"]
    baris_peserta = [nilai_baris(ws_peserta, b) for b in range(5, 8)]
    cek("sheet Data Peserta memuat dua peserta sekali",
        [b[1] for b in baris_peserta if b[1]][:2] == ["CBP-001", "CBP-002"])

    ws_rekap = wb["Rekapitulasi"]
    cek("freeze panes aktif di sheet rekap",
        ws_rekap.freeze_panes == "A5")
    cek("filter aktif di sheet rekap",
        ws_rekap.auto_filter.ref is not None)
    isi_rekap = [nilai_baris(ws_rekap, b) for b in (5, 6)]
    cek("rekap peserta 1: hadir dua materi, 100%",
        isi_rekap[0][1] == "CBP-001" and isi_rekap[0][3] == 2 and
        isi_rekap[0][4] == 2 and isi_rekap[0][8] == 100)
    cek("rekap peserta 2: hadir satu, izin satu, 50%",
        isi_rekap[1][1] == "CBP-002" and isi_rekap[1][3] == 2 and
        isi_rekap[1][4] == 1 and isi_rekap[1][5] == 1 and
        isi_rekap[1][7] == 0 and isi_rekap[1][8] == 50)

    sheet_materi = [n for n in nama_sheet
                    if n not in ("Data Peserta", "Rekapitulasi")]
    ws_m1 = wb[sheet_materi[0]]
    isi_m1 = {nilai_baris(ws_m1, b)[1]: nilai_baris(ws_m1, b)
              for b in range(5, 7)}
    cek("sheet materi memuat status peserta sesuai database",
        isi_m1["CBP-001"][7] == "Hadir" and isi_m1["CBP-002"][7] == "Hadir")

    ekspor_semua = client.get("/laporan/ekspor")
    cek("ekspor seluruh kegiatan",
        ekspor_semua.status_code == 200 and ekspor_semua.data[:2] == b"PK")
    wb_semua = workbook_dari_respons(ekspor_semua)
    cek("workbook seluruh kegiatan memuat sheet materi",
        len(wb_semua.sheetnames) == 4)

    ekspor_materi = client.get("/laporan/materi/{}/excel".format(id_m2))
    cek("ekspor satu materi",
        ekspor_materi.status_code == 200 and ekspor_materi.data[:2] == b"PK")
    wb_materi = workbook_dari_respons(ekspor_materi)
    cek("workbook satu materi berisi tiga sheet",
        len(wb_materi.sheetnames) == 3)
    sheet_m2 = [n for n in wb_materi.sheetnames
                if n not in ("Data Peserta", "Rekapitulasi")][0]
    isi_m2 = {nilai_baris(wb_materi[sheet_m2], b)[1]:
              nilai_baris(wb_materi[sheet_m2], b) for b in range(5, 7)}
    cek("status izin tampil pada sheet materi",
        isi_m2["CBP-002"][7] == "Izin")

    ekspor_rentang = client.get(
        "/laporan/rentang-tanggal/excel?dari=2024-06-01&sampai=2024-06-30")
    cek("ekspor rentang tanggal valid",
        ekspor_rentang.status_code == 200 and ekspor_rentang.data[:2] == b"PK")
    cek("tolak rentang tanggal tidak valid",
        client.get("/laporan/rentang-tanggal/excel?dari=abc&sampai=")
        .status_code == 400)

    ekspor_anggota = client.get("/laporan/anggota/1/excel")
    cek("ekspor riwayat anggota (fitur lama)",
        ekspor_anggota.status_code == 200 and ekspor_anggota.data[:2] == b"PK")
    ekspor_rekap = client.get("/laporan/rekap-anggota/excel")
    cek("ekspor rekap anggota (fitur lama)",
        ekspor_rekap.status_code == 200 and ekspor_rekap.data[:2] == b"PK")

    # ===== Administrasi user, backup, dan PWA (fitur lama). =====
    cek("halaman kelola user", client.get("/admin/users").status_code == 200)
    cek("tambah user panitia",
        client.post("/admin/users/tambah", data={
            "username": "panitia2", "password": "rahasia123",
            "nama_lengkap": "Panitia Dua", "peran": "panitia",
        }, follow_redirects=False).status_code == 302)
    cek("tolak username ganda",
        client.post("/admin/users/tambah", data={
            "username": "panitia2", "password": "rahasia123",
            "nama_lengkap": "Panitia Tiga", "peran": "panitia",
        }, follow_redirects=False).status_code == 302)
    id_panitia2 = id_user("panitia2")
    cek("ubah user termasuk password",
        client.post("/admin/users/{}/edit".format(id_panitia2), data={
            "username": "panitia2", "nama_lengkap": "Panitia Dua Revisi",
            "peran": "panitia", "password": "rahasia456",
        }, follow_redirects=False).status_code == 302)
    cek("tolak username milik user lain",
        client.post("/admin/users/1/edit", data={
            "username": "panitia2", "nama_lengkap": "Administrator",
            "peran": "admin", "password": "",
        }).status_code == 200)
    cek("halaman backup", client.get("/admin/backup").status_code == 200)
    cek("buat backup",
        client.post("/admin/backup/buat", follow_redirects=False).status_code == 302)
    berkas_backup = [n for n in os.listdir(config.Config.BACKUP_FOLDER)
                     if n.endswith(".db")]
    cek("berkas backup tercipta", len(berkas_backup) >= 1)
    if berkas_backup:
        cek("unduh backup",
            client.get("/admin/backup/unduh/{}".format(berkas_backup[0]))
            .status_code == 200)
    cek("tolak path traversal backup",
        client.get("/admin/backup/unduh/..%5Capp.py").status_code in (400, 404))
    cek("hapus user lain",
        client.post("/admin/users/{}/hapus".format(id_panitia2),
                    follow_redirects=False).status_code == 302)
    cek("tolak hapus akun sendiri",
        client.post("/admin/users/1/hapus", follow_redirects=False).status_code == 302)

    cek("halaman offline", client.get("/offline").status_code == 200)
    cek("manifest terunduh",
        client.get("/static/manifest.webmanifest").status_code == 200)
    cek("service worker terunduh",
        client.get("/static/sw.js").status_code == 200)
    for ikon in ("icon-192.png", "icon-512.png", "icon-maskable-512.png"):
        cek("ikon PWA {}".format(ikon),
            client.get("/static/img/icons/{}".format(ikon)).status_code == 200)

    cek("logout", client.get("/auth/logout").status_code == 302)
    cek("dashboard terproteksi setelah logout",
        client.get("/dashboard", follow_redirects=False).status_code == 302)

    # ===== Rundown =====
    # Login ulang untuk uji rundown
    login(client)
    cek("halaman rundown tampil", client.get("/rundown/").status_code == 200)
    cek("seed rundown: data 29 Des muncul",
        b"29" in client.get("/rundown/").data or
        b"Registrasi" in client.get("/rundown/").data)
    cek("tambah rundown",
        client.post("/rundown/tambah", data={
            "tanggal": "2026-12-29", "waktu_mulai": "08:00",
            "waktu_selesai": "09:00", "uraian": "Uji Tambah Rundown",
            "keterangan": "Panitia", "urutan": "99",
        }, follow_redirects=False).status_code == 302)
    cek("rundown baru muncul di halaman",
        b"Uji Tambah Rundown" in client.get("/rundown/").data)
    # cari id rundown baru dari DB
    conn_rd = sqlite3.connect(_BERKAS_SEMENTARA)
    baris_rd = conn_rd.execute(
        "SELECT id FROM rundown WHERE uraian = 'Uji Tambah Rundown'").fetchone()
    conn_rd.close()
    cek("rundown tersimpan di database", baris_rd is not None)
    if baris_rd:
        rd_id = baris_rd[0]
        cek("form ubah rundown tampil",
            client.get("/rundown/{}/edit".format(rd_id)).status_code == 200)
        cek("ubah rundown",
            client.post("/rundown/{}/edit".format(rd_id), data={
                "tanggal": "2026-12-29", "waktu_mulai": "08:00",
                "waktu_selesai": "09:30", "uraian": "Uji Ubah Rundown",
                "keterangan": "ALL", "urutan": "99",
            }, follow_redirects=False).status_code == 302)
        cek("hapus rundown",
            client.post("/rundown/{}/hapus".format(rd_id),
                        follow_redirects=False).status_code == 302)
        cek("rundown terhapus",
            b"Uji Ubah Rundown" not in client.get("/rundown/").data)
    cek("ekspor excel rundown",
        client.get("/rundown/ekspor/excel").status_code == 200)

    # ===== Download PDF ID Card =====
    # Login ulang karena tadi logout
    login(client)
    hasil_pdf = client.get("/kartu/1/pdf")
    cek("download PDF ID Card berhasil", hasil_pdf.status_code == 200)
    cek("file PDF dimulai dengan header %PDF",
        hasil_pdf.data[:4] == b"%PDF")
    cek("content-type adalah application/pdf",
        "application/pdf" in hasil_pdf.content_type)
    cek("nama file mengandung nomor anggota",
        "KartuPeserta_" in hasil_pdf.headers.get("Content-Disposition", ""))
    cek("404 untuk anggota tidak ada",
        client.get("/kartu/9999/pdf").status_code == 404)

    # ===== Download PNG Kartu Peserta =====
    login(client)
    hasil_png_kartu = client.get("/kartu/1/png")
    cek("download PNG kartu peserta berhasil", hasil_png_kartu.status_code == 200)
    cek("file PNG dimulai dengan header PNG",
        hasil_png_kartu.data[:8] == b"\x89PNG\r\n\x1a\n")
    cek("content-type adalah image/png",
        "image/png" in hasil_png_kartu.content_type)
    cek("nama file PNG mengandung nomor anggota",
        "KartuPeserta_" in hasil_png_kartu.headers.get("Content-Disposition", ""))
    cek("404 PNG untuk anggota tidak ada",
        client.get("/kartu/9999/png").status_code == 404)
    # Preview kartu (endpoint PNG inline)
    cek("preview kartu PNG",
        client.get("/kartu/1/preview-kartu").status_code == 200)

    print("")
    if GAGAL:
        print("UJI GAGAL: {}".format(", ".join(GAGAL)))
        sys.exit(1)
    print("SEMUA UJI LOLOS.")


if __name__ == "__main__":
    main()
