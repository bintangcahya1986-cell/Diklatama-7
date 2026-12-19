"""Utilitas upload dan pengelolaan foto profil peserta SIP-CBP KPP.

Validasi format (jpg/jpeg/png/webp) dan ukuran maksimal (3 MB).
Nama file di-hash dari nomor identitas agar tidak ada tabrakan nama,
dan file lama otomatis dihapus saat foto baru diunggah.
"""
import os
import hashlib

from werkzeug.utils import secure_filename

from config import Config


def _pastikan_folder():
    """Membuat folder upload foto bila belum ada."""
    os.makedirs(Config.FOTO_FOLDER, exist_ok=True)


def ekstensi_valid(nama_file):
    """True bila ekstensi file termasuk dalam daftar yang diizinkan."""
    ext = nama_file.rsplit(".", 1)[-1].lower() if "." in nama_file else ""
    return ext in Config.FOTO_EKSTENSI


def nama_file_foto(nomor_identitas, nama_asli):
    """Menghasilkan nama file deterministik dari nomor identitas anggota.

    Format: foto_<hash8>.<ekstensi>
    Hash dihitung dari nomor identitas sehingga setiap peserta selalu punya
    nama file yang sama dan file lama mudah ditemukan untuk dihapus.
    """
    ext = nama_asli.rsplit(".", 1)[-1].lower()
    hash8 = hashlib.sha1(nomor_identitas.encode()).hexdigest()[:8]
    return "foto_{}.{}".format(hash8, ext)


def simpan_foto(file_obj, nomor_identitas):
    """Menyimpan file foto ke disk dan mengembalikan path relatif untuk DB.

    Mengembalikan (path_relatif, None) bila berhasil, atau (None, pesan_error)
    bila validasi gagal atau terjadi kesalahan saat menyimpan.

    path_relatif bertipe string 'uploads/foto/<nama>' — cocok langsung
    dipakai di url_for('static', filename=path_relatif).
    """
    if file_obj is None or file_obj.filename == "":
        return None, "Tidak ada file yang dipilih."

    nama_asli = secure_filename(file_obj.filename)
    if not ekstensi_valid(nama_asli):
        return None, "Format file tidak didukung. Gunakan JPG, PNG, atau WebP."

    # Baca ke memori untuk cek ukuran tanpa menyimpan dua kali.
    data = file_obj.read()
    if len(data) > Config.FOTO_MAKS_BYTES:
        return None, "Ukuran file terlalu besar. Maksimal 3 MB."

    _pastikan_folder()
    nama = nama_file_foto(nomor_identitas, nama_asli)
    path_disk = os.path.join(Config.FOTO_FOLDER, nama)
    with open(path_disk, "wb") as f:
        f.write(data)

    # Path relatif dari static/ untuk dipakai url_for.
    return "uploads/foto/{}".format(nama), None


def hapus_foto(path_relatif):
    """Menghapus file foto dari disk; tidak melempar exception bila tidak ada."""
    if not path_relatif:
        return
    path_disk = os.path.join(
        os.path.dirname(Config.FOTO_FOLDER),
        os.pardir,
        "static", path_relatif,
    )
    path_disk = os.path.normpath(
        os.path.join(Config.FOTO_FOLDER, "..", os.path.basename(path_relatif))
    )
    try:
        if os.path.isfile(path_disk):
            os.remove(path_disk)
    except OSError:
        pass


def hapus_foto_lama(nomor_identitas):
    """Menghapus semua file foto lama peserta tanpa peduli ekstensinya."""
    _pastikan_folder()
    hash8 = hashlib.sha1(nomor_identitas.encode()).hexdigest()[:8]
    for ext in Config.FOTO_EKSTENSI:
        path = os.path.join(Config.FOTO_FOLDER, "foto_{}.{}".format(hash8, ext))
        try:
            if os.path.isfile(path):
                os.remove(path)
        except OSError:
            pass
