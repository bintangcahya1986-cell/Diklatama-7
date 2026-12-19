"""Aplikasi SIP-CBP KPP.

Sistem Informasi Presensi dan Administrasi CBP-KPP DKAC Sugio.
Entry point aplikasi Flask: membuat aplikasi lewat factory create_app(),
mendaftarkan seluruh blueprint, menyiapkan database, dan mengisi data awal.
"""
from config import Config
from database.db import init_app, init_db
from database.seed import seed_data
from routes import admin, anggota, auth, dashboard, kartu, kegiatan, laporan, presensi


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

    # Daftarkan seluruh blueprint agar aplikasi jalan tanpa error sejak tahap awal.
    for blueprint in (auth.bp, dashboard.bp, anggota.bp, kartu.bp,
                     kegiatan.bp, presensi.bp, laporan.bp, admin.bp):
        app.register_blueprint(blueprint)

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, host="0.0.0.0", port=5000)
