"""Query tabel anggota: data keanggotaan CBP-KPP DKAC Sugio."""
from database.db import get_db

# Kolom opsional yang boleh kosong saat menambah/mengubah anggota.
KOLOM_ANGGOTA = [
    "nomor_identitas", "nama_lengkap", "jenis_kelamin", "tempat_lahir",
    "tanggal_lahir", "alamat", "nomor_hp", "jabatan", "asal_ranting",
    "jenjang_kaderisasi", "tahun_gabung", "status_keanggotaan", "foto",
]


def get_all_anggota():
    """Mengambil seluruh anggota terurut nomor identitas."""
    return get_db().execute("SELECT * FROM anggota ORDER BY nomor_identitas").fetchall()


def get_anggota_by_id(anggota_id):
    """Mengambil satu anggota berdasarkan id."""
    return get_db().execute("SELECT * FROM anggota WHERE id = ?", (anggota_id,)).fetchone()


def create_anggota(data):
    """Menambah anggota baru; nomor identitas otomatis bila tidak dikirim."""
    db = get_db()
    data = dict(data)
    data.setdefault("status_keanggotaan", "aktif")
    if not data.get("nomor_identitas"):
        data["nomor_identitas"] = get_next_nomor_identitas()
    kolom = [k for k in KOLOM_ANGGOTA if k in data]
    placeholder = ", ".join(["?"] * len(kolom))
    db.execute(
        "INSERT INTO anggota ({}) VALUES ({})".format(", ".join(kolom), placeholder),
        [data[k] for k in kolom],
    )
    db.commit()


def update_anggota(anggota_id, data):
    """Memperbarui data anggota; nomor identitas tidak pernah diubah di sini."""
    db = get_db()
    data = {k: v for k, v in data.items() if k in KOLOM_ANGGOTA and k != "nomor_identitas"}
    if not data:
        return
    set_clause = ", ".join(["{} = ?".format(k) for k in data])
    db.execute(
        "UPDATE anggota SET {} WHERE id = ?".format(set_clause),
        list(data.values()) + [anggota_id],
    )
    db.commit()


def delete_anggota(anggota_id):
    """Menghapus anggota beserta relasinya (presensi/token ikut ter-CASCADE)."""
    db = get_db()
    db.execute("DELETE FROM anggota WHERE id = ?", (anggota_id,))
    db.commit()


def search_anggota(kata_kunci):
    """Mencari anggota berdasarkan nama, nomor identitas, atau jabatan."""
    like = "%{}%".format(kata_kunci)
    return get_db().execute(
        "SELECT * FROM anggota WHERE nama_lengkap LIKE ? OR nomor_identitas LIKE ? "
        "OR jabatan LIKE ? ORDER BY nomor_identitas",
        (like, like, like),
    ).fetchall()


def get_jumlah_anggota_aktif():
    """Menghitung anggota berstatus aktif (dasar hitung ketidakhadiran)."""
    row = get_db().execute(
        "SELECT COUNT(*) AS jumlah FROM anggota WHERE status_keanggotaan = 'aktif'"
    ).fetchone()
    return row["jumlah"]


def get_next_nomor_identitas():
    """Menentukan nomor identitas berikutnya dengan format CBP-001.

    Nomor dihitung dari id maksimum yang pernah terpakai ditambah satu sehingga
    nomor yang sudah dipakai tidak digunakan ulang meskipun anggotanya dihapus.
    """
    row = get_db().execute("SELECT MAX(id) AS maks FROM anggota").fetchone()
    berikutnya = (row["maks"] or 0) + 1
    return "CBP-{:03d}".format(berikutnya)
