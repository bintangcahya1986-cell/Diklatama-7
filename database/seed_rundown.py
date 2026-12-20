"""Seed data rundown DIKLATAMA VII CBP-KPP DKAC Sugio.

Data jadwal 29–31 Desember 2026 dimasukkan sekali;
fungsi ini tidak dijalankan bila tabel rundown sudah berisi data.
"""
from database.db import get_db


def seed_rundown():
    """Mengisi jadwal DIKLATAMA VII bila tabel rundown masih kosong."""
    db = get_db()
    jumlah = db.execute("SELECT COUNT(*) AS n FROM rundown").fetchone()["n"]
    if jumlah > 0:
        return  # sudah diisi sebelumnya

    # Format: (tanggal, waktu_mulai, waktu_selesai, uraian, keterangan, urutan)
    data = [
        # ── Hari 1 : 29 Desember 2026 ──
        ("2026-12-29", "07:00", "08:00",  "Registrasi Peserta",                           "Panitia",           1),
        ("2026-12-29", "08:00", "08:30",  "Pembukaan",                                     "Panitia & DKC",     2),
        ("2026-12-29", "08:30", "09:00",  "Menyanyikan Lagu Indonesia Raya & Mars IPNU/IPPNU", "ALL",           3),
        ("2026-12-29", "09:00", "09:30",  "Sambutan Ketua Panitia",                        "Panitia",           4),
        ("2026-12-29", "09:30", "10:00",  "Sambutan Ketua DKC",                            "DKC",               5),
        ("2026-12-29", "10:00", "10:30",  "Sambutan dan Pembukaan Resmi",                  "DKC",               6),
        ("2026-12-29", "10:30", "11:00",  "Istirahat",                                     "ALL",               7),
        ("2026-12-29", "11:00", "12:00",  "Materi 1: Ke-IPNU-an dan Ke-IPPNU-an",          "Narasumber",        8),
        ("2026-12-29", "12:00", "13:00",  "ISHOMA",                                        "ALL",               9),
        ("2026-12-29", "13:00", "14:30",  "Materi 2: Ke-NU-an",                            "Narasumber",        10),
        ("2026-12-29", "14:30", "16:00",  "Materi 3: Ke-Pelajar-an",                       "Narasumber",        11),
        ("2026-12-29", "16:00", "16:30",  "Istirahat & Sholat Ashar",                      "ALL",               12),
        ("2026-12-29", "16:30", "18:00",  "Materi 4: Kepemimpinan",                        "Narasumber",        13),
        ("2026-12-29", "18:00", "19:30",  "ISHOMA",                                        "ALL",               14),
        ("2026-12-29", "19:30", "21:00",  "Materi 5: Organisasi dan Administrasi",         "Narasumber",        15),
        ("2026-12-29", "21:00", "21:30",  "Refleksi & Evaluasi Hari 1",                    "Panitia",           16),
        ("2026-12-29", "21:30", None,     "Istirahat",                                     "ALL",               17),

        # ── Hari 2 : 30 Desember 2026 ──
        ("2026-12-30", "04:30", "05:30",  "Qiyamul Lail & Sholat Subuh Berjamaah",        "ALL",               1),
        ("2026-12-30", "05:30", "06:30",  "Olahraga Pagi",                                 "ALL",               2),
        ("2026-12-30", "06:30", "07:30",  "Mandi & Persiapan",                             "ALL",               3),
        ("2026-12-30", "07:30", "08:00",  "Sarapan",                                       "ALL",               4),
        ("2026-12-30", "08:00", "09:30",  "Materi 6: Aswaja",                              "Narasumber",        5),
        ("2026-12-30", "09:30", "11:00",  "Materi 7: Wawasan Kebangsaan",                  "Narasumber",        6),
        ("2026-12-30", "11:00", "11:30",  "Istirahat",                                     "ALL",               7),
        ("2026-12-30", "11:30", "12:00",  "Materi 8: CBP-KPP dan Fungsinya",               "Narasumber",        8),
        ("2026-12-30", "12:00", "13:00",  "ISHOMA",                                        "ALL",               9),
        ("2026-12-30", "13:00", "14:30",  "Materi 9: Bela Negara",                         "Narasumber",        10),
        ("2026-12-30", "14:30", "16:00",  "PBB (Peraturan Baris Berbaris)",                "Panitia",           11),
        ("2026-12-30", "16:00", "16:30",  "Istirahat & Sholat Ashar",                      "ALL",               12),
        ("2026-12-30", "16:30", "18:00",  "Outbound / Permainan Edukatif",                 "Panitia",           13),
        ("2026-12-30", "18:00", "19:30",  "ISHOMA",                                        "ALL",               14),
        ("2026-12-30", "19:30", "21:00",  "Materi 10: Teknik Persidangan",                 "Narasumber",        15),
        ("2026-12-30", "21:00", "22:00",  "Malam Keakraban & Pentas Seni",                 "ALL",               16),
        ("2026-12-30", "22:00", None,     "Istirahat",                                     "ALL",               17),

        # ── Hari 3 : 31 Desember 2026 ──
        ("2026-12-31", "04:30", "05:30",  "Qiyamul Lail & Sholat Subuh Berjamaah",        "ALL",               1),
        ("2026-12-31", "05:30", "06:30",  "Olahraga Pagi",                                 "ALL",               2),
        ("2026-12-31", "06:30", "07:30",  "Mandi & Persiapan",                             "ALL",               3),
        ("2026-12-31", "07:30", "08:00",  "Sarapan",                                       "ALL",               4),
        ("2026-12-31", "08:00", "09:30",  "Evaluasi & Sidang Pleno",                       "ALL",               5),
        ("2026-12-31", "09:30", "11:00",  "Pembuatan Rencana Kerja",                       "ALL",               6),
        ("2026-12-31", "11:00", "11:30",  "Istirahat",                                     "ALL",               7),
        ("2026-12-31", "11:30", "12:00",  "Pembacaan Ikrar Peserta DIKLATAMA",             "ALL",               8),
        ("2026-12-31", "12:00", "13:00",  "ISHOMA",                                        "ALL",               9),
        ("2026-12-31", "13:00", "14:00",  "Persiapan Penutupan",                           "Panitia",           10),
        ("2026-12-31", "14:00", "15:00",  "Upacara Penutupan",                             "Panitia & DKC",     11),
        ("2026-12-31", "15:00", None,     "Sayonara & Kepulangan Peserta",                 "ALL",               12),
    ]

    for row in data:
        db.execute(
            "INSERT INTO rundown (tanggal, waktu_mulai, waktu_selesai, "
            "uraian, keterangan, urutan) VALUES (?,?,?,?,?,?)",
            row,
        )
    db.commit()
