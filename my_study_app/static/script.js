// --- UI/UX LOGIC ---

// --- NAVIGATION & MOBILE MENU ---
const sidebar = document.getElementById('sidebar');
const mobileMenuBtn = document.getElementById('mobile-menu-btn');

// Toggle Mobile Sidebar
if (mobileMenuBtn) {
    mobileMenuBtn.addEventListener('click', function() {
        sidebar.classList.toggle('-translate-x-full');
        sidebar.classList.toggle('open');
    });
}

// Navigation Logic
// Menggunakan URL parameter 'page' dari Flask untuk mempertahankan halaman setelah POST/Redirect
const urlParams = new URLSearchParams(window.location.search);
let activePage = urlParams.get('page') || 'dashboard'; // Default ke dashboard

// Pengecekan Halaman Aktif saat load
document.querySelectorAll('.page').forEach(page => {
    page.classList.add('hidden');
    page.classList.remove('active');
});

const initialPageElement = document.getElementById(activePage + '-page');
if (initialPageElement) {
    initialPageElement.classList.remove('hidden');
    initialPageElement.classList.add('active');
}

// Menentukan item Navigasi yang aktif
document.querySelectorAll('.nav-item').forEach(item => {
    const pageId = item.getAttribute('data-page');
    
    if (pageId === activePage) {
        item.classList.add('active');
    } else {
        item.classList.remove('active');
    }

    item.addEventListener('click', function() {
        const newPageId = this.getAttribute('data-page');
        
        // Redirect ke halaman tanpa reload, hanya ganti konten
        document.querySelectorAll('.nav-item').forEach(nav => nav.classList.remove('active'));
        this.classList.add('active');
        
        document.querySelectorAll('.page').forEach(page => page.classList.add('hidden'));
        document.getElementById(newPageId + '-page').classList.remove('hidden');

        // Update URL hash/state (opsional, untuk UX yang lebih baik)
        history.pushState(null, '', `/?page=${newPageId}`);

        // Tutup sidebar di mobile setelah diklik
        if (window.innerWidth <= 768) {
            sidebar.classList.remove('open');
            sidebar.classList.add('-translate-x-full');
        }
    });
});


// --- MODAL CONTROLS ---
document.getElementById('add-schedule').addEventListener('click', function() {
    document.getElementById('schedule-modal').classList.remove('hidden');
});

document.getElementById('add-task').addEventListener('click', function() {
    document.getElementById('task-modal').classList.remove('hidden');
});

document.getElementById('add-note').addEventListener('click', function() {
    document.getElementById('note-modal').classList.remove('hidden');
});

// Tutup Modal menggunakan tombol 'X'
document.querySelectorAll('.close-modal').forEach(button => {
    button.addEventListener('click', function() {
        const modalId = this.getAttribute('data-modal');
        document.getElementById(modalId).classList.add('hidden');
    });
});

// Tutup Modal menggunakan tombol 'Cancel'
document.querySelectorAll('.close-modal-btn').forEach(button => {
    button.addEventListener('click', function() {
        // Ambil ID modal dari induk terdekat
        const modal = this.closest('.modal-overlay');
        if (modal) {
            modal.classList.add('hidden');
        }
    });
});

// --- SCHEDULE FILTERING ---
document.getElementById('day-filter').addEventListener('change', function() {
    const selectedDay = this.value;
    const tableRows = document.querySelectorAll('.schedule-table tbody tr'); 

    tableRows.forEach(row => {
        // Ambil teks hari dari kolom dengan class 'schedule-day'
        const dayCell = row.querySelector('.schedule-day').textContent.trim();
        if (selectedDay === 'All' || dayCell === selectedDay) {
            row.style.display = ''; 
        } else {
            row.style.display = 'none'; 
        }
    });
});