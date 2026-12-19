// Skrip umum antarmuka SIP-CBP KPP.

// Toggle sidebar pada layar kecil: membuka/menutup laci menu navigasi.
document.addEventListener('DOMContentLoaded', function () {
    var sidebar  = document.getElementById('sidebar');
    var backdrop = document.getElementById('sidebarBackdrop');
    var toggle   = document.getElementById('sidebarToggle');
    if (!sidebar || !backdrop || !toggle) { return; }

    function setSidebar(terbuka) {
        sidebar.classList.toggle('show', terbuka);
        backdrop.classList.toggle('show', terbuka);
        toggle.setAttribute('aria-expanded', terbuka ? 'true' : 'false');
    }

    toggle.addEventListener('click', function () {
        setSidebar(!sidebar.classList.contains('show'));
    });

    backdrop.addEventListener('click', function () {
        setSidebar(false);
    });

    // Tutup sidebar saat link menu diklik (di HP, navigasi langsung menutup laci).
    sidebar.querySelectorAll('.nav-link-sidebar').forEach(function (link) {
        link.addEventListener('click', function () {
            if (window.innerWidth < 992) { setSidebar(false); }
        });
    });
});

// Registrasi service worker PWA — hanya pada origin yang aman.
if ('serviceWorker' in navigator &&
    (location.protocol === 'https:' ||
     location.hostname === 'localhost' ||
     location.hostname === '127.0.0.1')) {
    window.addEventListener('load', function () {
        navigator.serviceWorker.register('/static/sw.js').catch(function () {
            // Abaikan: aplikasi tetap berjalan normal tanpa mode offline.
        });
    });
}
