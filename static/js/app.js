// Skrip umum antarmuka SIP-CBP KPP.

// Toggle sidebar pada layar kecil: membuka/menutup laci menu navigasi.
document.addEventListener('DOMContentLoaded', function () {
    var sidebar = document.getElementById('sidebar');
    var backdrop = document.getElementById('sidebarBackdrop');
    var toggle = document.getElementById('sidebarToggle');
    if (!sidebar || !backdrop || !toggle) {
        return;
    }

    function setSidebar(terbuka) {
        sidebar.classList.toggle('show', terbuka);
        backdrop.classList.toggle('show', terbuka);
    }

    toggle.addEventListener('click', function () {
        setSidebar(!sidebar.classList.contains('show'));
    });

    backdrop.addEventListener('click', function () {
        setSidebar(false);
    });
});
