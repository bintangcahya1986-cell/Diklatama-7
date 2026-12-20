"""Aplikasi SIP-CBP KPP.

Sistem Informasi Presensi dan Administrasi CBP-KPP DKAC Sugio.
Entry point aplikasi Flask: membuat aplikasi lewat factory create_app(),
mendaftarkan seluruh blueprint, menyiapkan database, dan mengisi data awal.
"""
from config import Config
from database.db import init_app, init_db
from database.seed import seed_data
from database.seed_rundown import seed_rundown
from flask import render_template
from routes import (admin, anggota, auth, dashboard, kartu, kegiatan,
                    laporan, materi, presensi, rundown)


def _format_wib(nilai):
    """Filter Jinja2: format timestamp DB sebagai 'DD-MM-YYYY HH:MM:SS WIB'."""
    if not nilai:
        return "-"
    teks = str(nilai)
    # Ambil bagian YYYY-MM-DD HH:MM:SS saja.
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            from datetime import datetime
            dt = datetime.strptime(teks[:19], fmt[:len(teks[:19])])
            return dt.strftime("%d-%m-%Y %H:%M:%S") + " WIB"
        except ValueError:
            continue
    return teks


def create_app():
    """Membuat instance aplikasi Flask beserta database dan seluruh blueprint."""
    from flask import Flask

    app = Flask(__name__)
    app.config.from_object(Config)

    # Siapkan struktur database sekali saat aplikasi pertama kali dijalankan.
    init_app(app)
    with app.app_context():
        init_db()
        seed_data()
        seed_rundown()

    # Daftarkan filter Jinja2 format waktu WIB.
    app.jinja_env.filters["wib"] = _format_wib

    # Daftarkan seluruh blueprint agar aplikasi jalan tanpa error sejak tahap awal.
    for blueprint in (auth.bp, dashboard.bp, anggota.bp, kartu.bp,
                     kegiatan.bp, materi.bp, presensi.bp, laporan.bp,
                     rundown.bp, admin.bp):
        app.register_blueprint(blueprint)

    # Halaman offline PWA: disajikan service worker saat jaringan tidak tersedia.
    @app.route("/offline")
    def offline():
        """Menampilkan pemberitahuan mode offline untuk PWA."""
        return render_template("offline.html")

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(
        debug=True,
        host="0.0.0.0",
        port=5000,
        ssl_context=("cert.pem", "key.pem")
    )