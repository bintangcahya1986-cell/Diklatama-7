// Skrip pemindaian QR presensi per materi SIP-CBP KPP (Html5Qrcode).
// Alur: pilih kegiatan berlangsung -> pilih materi sesi -> mulai kamera ->
// setiap QR terbaca dikirim ke /presensi/proses -> hasil ditampilkan.

(function () {
    'use strict';

    var pilihKegiatan = document.getElementById('pilihKegiatan');
    var pilihMateri = document.getElementById('pilihMateri');
    var tombolMulai = document.getElementById('mulaiScan');
    var tombolStop = document.getElementById('stopScan');
    var areaHasil = document.getElementById('hasilScan');
    var scanner = null;
    var berjalan = false;
    var terakhirDikirim = '';
    var waktuKirim = 0;

    function isiPilihanMateri(daftar) {
        if (!pilihMateri) { return; }
        pilihMateri.innerHTML = '';
        var opsiKegiatan = document.createElement('option');
        opsiKegiatan.value = '';
        opsiKegiatan.textContent = '- tanpa materi (presensi kegiatan) -';
        pilihMateri.appendChild(opsiKegiatan);
        (daftar || []).forEach(function (m) {
            var opsi = document.createElement('option');
            opsi.value = String(m.id);
            var teks = m.nama_materi;
            if (m.jam_mulai) { teks += ' (' + m.jam_mulai; }
            if (m.jam_selesai) { teks += '-' + m.jam_selesai; }
            if (m.jam_mulai) { teks += ')'; }
            opsi.textContent = teks;
            pilihMateri.appendChild(opsi);
        });
    }

    function muatMateri(kegiatanId) {
        if (!kegiatanId) { isiPilihanMateri([]); return; }
        fetch('/presensi/materi/' + kegiatanId)
            .then(function (res) { return res.json(); })
            .then(isiPilihanMateri)
            .catch(function () { isiPilihanMateri([]); });
    }

    function tampilkanHasil(status, pesan) {
        if (!areaHasil) { return; }
        var kelas = 'alert alert-dismissible fade show ';
        if (status === 'tercatat') { kelas += 'alert-success'; }
        else if (status === 'ganda') { kelas += 'alert-warning'; }
        else { kelas += 'alert-danger'; }
        areaHasil.innerHTML =
            '<div class="' + kelas + '" role="alert">' + pesan +
            '<button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Tutup"></button></div>';
    }

    function bunyi(isi) {
        try {
            var ctx = new (window.AudioContext || window.webkitAudioContext)();
            var osil = ctx.createOscillator();
            var gain = ctx.createGain();
            osil.frequency.value = isi ? 880 : 220;
            osil.connect(gain);
            gain.connect(ctx.destination);
            osil.start();
            gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.25);
            osil.stop(ctx.currentTime + 0.25);
        } catch (err) { /* abaikan bila browser memblokir audio */ }
    }

    function kirimToken(token) {
        var sekarang = Date.now();
        if (token === terakhirDikirim && (sekarang - waktuKirim) < 4000) {
            return; // cegah pengiriman berulang untuk frame kamera yang sama.
        }
        terakhirDikirim = token;
        waktuKirim = sekarang;

        fetch('/presensi/proses', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                token: token,
                kegiatan_id: pilihKegiatan ? pilihKegiatan.value : '',
                materi_id: pilihMateri ? pilihMateri.value : ''
            })
        }).then(function (res) { return res.json(); }).then(function (hasil) {
            tampilkanHasil(hasil.status, hasil.pesan);
            bunyi(hasil.sukses);
        }).catch(function () {
            tampilkanHasil('gagal', 'Gagal menghubungi server. Periksa koneksi lalu ulangi.');
        });
    }

    function mulai() {
        if (!pilihKegiatan || !pilihKegiatan.value) {
            tampilkanHasil('gagal', 'Pilih kegiatan yang sedang berlangsung terlebih dahulu.');
            return;
        }
        if (berjalan) { return; }
        scanner = new Html5Qrcode('reader');
        scanner.start(
            { facingMode: 'environment' },
            { fps: 10, qrbox: { width: 220, height: 220 } },
            function (teksTerbaca) { kirimToken(teksTerbaca); },
            function () { /* abaikan frame tanpa QR */ }
        ).then(function () {
            berjalan = true;
            tombolMulai.disabled = true;
            tombolStop.disabled = false;
        }).catch(function (err) {
            tampilkanHasil('gagal', 'Kamera tidak dapat diakses: ' + err);
        });
    }

    function stop() {
        if (scanner && berjalan) {
            scanner.stop().then(function () {
                scanner.clear();
                berjalan = false;
                tombolMulai.disabled = false;
                tombolStop.disabled = true;
            }).catch(function () { /* abaikan */ });
        }
    }

    if (pilihKegiatan) {
        pilihKegiatan.addEventListener('change', function () {
            muatMateri(pilihKegiatan.value);
        });
        muatMateri(pilihKegiatan.value);
    }
    if (tombolMulai) { tombolMulai.addEventListener('click', mulai); }
    if (tombolStop) { tombolStop.addEventListener('click', stop); }
})();
