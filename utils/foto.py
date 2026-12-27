"""Utilitas upload dan pengelolaan foto profil peserta SIP-CBP KPP.

Nama file foto berbasis ID internal peserta (anggota.id), bukan nomor
identitas. Ini memastikan:
  - Dua peserta dengan nomor identitas sama punya file foto berbeda.
  - Mengedit nomor identitas tidak mengubah, menghapus, atau menukar foto.
  - Menghapus foto hanya menghapus foto peserta yang bersangkutan.
"""
import os

from werkzeug.utils import secure_filename

from config import Config


def _pastikan_folder():
    os.makedirs(Config.FOTO_FOLDER, exist_ok=True)


def ekstensi_valid(nama_file):
    ext = nama_file.rsplit(".", 1)[-1].lower() if "." in nama_file else ""
    return ext in Config.FOTO_EKSTENSI


def nama_file_foto(anggota_id, nama_asli):
    """Menghasilkan nama file foto dari ID internal peserta.

    Format: foto_id<anggota_id>.<ekstensi>
    Berbasis anggota_id (integer unik) sehingga dua peserta dengan
    nomor identitas sama tetap punya nama file yang berbeda.
    """
    ext = nama_asli.rsplit(".", 1)[-1].lower()
    return "foto_id{}.{}".format(int(anggota_id), ext)


def simpan_foto(file_obj, anggota_id):
    """Menyimpan file foto dan mengembalikan (path_relatif, None) atau (None, error).

    path_relatif: 'uploads/foto/<nama>' — langsung dipakai url_for('static').
    """
    if file_obj is None or file_obj.filename == "":
        return None, "Tidak ada file yang dipilih."

    nama_asli = secure_filename(file_obj.filename)
    if not ekstensi_valid(nama_asli):
        return None, "Format file tidak didukung. Gunakan JPG, PNG, atau WebP."

    data = file_obj.read()
    if len(data) > Config.FOTO_MAKS_BYTES:
        return None, "Ukuran file terlalu besar. Maksimal 3 MB."

    _pastikan_folder()
    # Hapus foto lama peserta ini (semua ekstensi) sebelum menyimpan yang baru
    hapus_foto_peserta(anggota_id)

    nama = nama_file_foto(anggota_id, nama_asli)
    path_disk = os.path.join(Config.FOTO_FOLDER, nama)
    with open(path_disk, "wb") as f:
        f.write(data)

    return "uploads/foto/{}".format(nama), None


def hapus_foto(path_relatif):
    """Menghapus satu file foto berdasarkan path relatif dari static/."""
    if not path_relatif:
        return
    nama = os.path.basename(path_relatif)
    path_disk = os.path.join(Config.FOTO_FOLDER, nama)
    try:
        if os.path.isfile(path_disk):
            os.remove(path_disk)
    except OSError:
        pass


def hapus_foto_peserta(anggota_id):
    """Menghapus semua file foto milik satu peserta (semua ekstensi).

    Aman dipanggil meski belum ada foto — tidak memunculkan error.
    Tidak mempengaruhi foto peserta lain sama sekali.
    """
    if not anggota_id:
        return
    _pastikan_folder()
    for ext in Config.FOTO_EKSTENSI:
        path = os.path.join(
            Config.FOTO_FOLDER, "foto_id{}.{}".format(int(anggota_id), ext))
        try:
            if os.path.isfile(path):
                os.remove(path)
        except OSError:
            pass


# --- Fungsi lama (kompatibilitas mundur untuk foto yang sudah ada di DB) ---
def hapus_foto_lama(nomor_identitas_atau_id):
    """Alias untuk hapus_foto_peserta; menerima anggota_id sebagai argumen.

    Fungsi ini dipertahankan agar tidak ada pemanggil yang rusak.
    Jika argumen adalah integer, diteruskan ke hapus_foto_peserta.
    Jika string (nomor identitas lama), tidak melakukan apa-apa karena
    file foto lama berbasis nomor identitas sudah tidak dibuat lagi.
    """
    if isinstance(nomor_identitas_atau_id, int):
        hapus_foto_peserta(nomor_identitas_atau_id)
    # String nomor identitas: abaikan (file lama tidak dihapus massal)
