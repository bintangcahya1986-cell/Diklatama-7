// Service worker PWA SIP-CBP KPP.
// Strategi: pra-cache kerangka antarmuka agar aplikasi bisa dibuka saat offline
// (mode lihat-saja), dan selalu ambil dari jaringan untuk data dinamis.

var CACHE = 'sip-cbp-kpp-v1';
var ASET_INTI = [
    '/offline',
    '/static/css/style.css',
    '/static/js/app.js',
    '/static/img/logo_cbp.png',
    '/static/img/logo_kpp.png',
    '/static/manifest.webmanifest'
];

self.addEventListener('install', function (event) {
    event.waitUntil(
        caches.open(CACHE).then(function (cache) {
            return cache.addAll(ASET_INTI);
        }).then(function () {
            return self.skipWaiting();
        })
    );
});

self.addEventListener('activate', function (event) {
    event.waitUntil(
        caches.keys().then(function (nama) {
            return Promise.all(nama.map(function (k) {
                if (k !== CACHE) { return caches.delete(k); }
            }));
        }).then(function () {
            return self.clients.claim();
        })
    );
});

self.addEventListener('fetch', function (event) {
    var permintaan = event.request;

    if (permintaan.method !== 'GET') {
        return; // presensi dan data lain selalu lewat jaringan.
    }

    var url = new URL(permintaan.url);

    if (url.origin === self.location.origin && url.pathname.startsWith('/static/')) {
        // Aset statis: cache dulu, perbarui di belakang bila ada versi baru.
        event.respondWith(
            caches.match(permintaan).then(function (tersimpan) {
                var ambil = fetch(permintaan).then(function (res) {
                    if (res.ok) {
                        var salinan = res.clone();
                        caches.open(CACHE).then(function (cache) {
                            cache.put(permintaan, salinan);
                        });
                    }
                    return res;
                }).catch(function () { return tersimpan; });
                return tersimpan || ambil;
            })
        );
        return;
    }

    if (permintaan.mode === 'navigate') {
        // Halaman: coba jaringan, bila gagal tampilkan halaman offline.
        event.respondWith(
            fetch(permintaan).catch(function () {
                return caches.match('/offline');
            })
        );
    }
});
