// 1. Tentukan alamat API Gateway Anda
const API_BASE_URL = 'http://localhost:3000';

// 2. Fungsi Helper untuk Autentikasi
// Fungsi ini akan digunakan bersama oleh login.html dan dashboard.html

/**
 * Mengambil token JWT dari localStorage.
 */
function getToken() {
    return localStorage.getItem('token');
}

/**
 * Mengambil data user yang tersimpan dari localStorage.
 */
function getUser() {
    const user = localStorage.getItem('user');
    // Jika ada data, parse dari JSON, jika tidak, kembalikan null
    return user ? JSON.parse(user) : null;
}

/**
 * Menghapus data sesi dari localStorage dan mengarahkan ke halaman login.
 */
function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    window.location.href = 'login.html';
}

/**
 * Memvalidasi sesi pengguna setiap kali halaman dimuat.
 */
function checkLogin() {
    const token = getToken();

    if (!token) {
        // Jika TIDAK ada token (belum login):
        // Dan jika kita TIDAK sedang di halaman login,
        // paksa kembali ke halaman login.
        if (window.location.pathname.endsWith('login.html') === false) {
            window.location.href = 'login.html';
        }
    } else {
        // Jika ADA token (sudah login):
        // Dan jika kita sedang di halaman login,
        // otomatis arahkan ke dashboard.
        if (window.location.pathname.endsWith('login.html')) {
            window.location.href = 'dashboard.html';
        }
    }
}

// 3. Jalankan validasi sesi segera saat file auth.js dimuat
checkLogin();

// 4. Logika Spesifik untuk Halaman Login
// Kita cek dulu apakah elemen 'loginForm' ada di halaman ini
const loginForm = document.getElementById('loginForm');

if (loginForm) {
    // Jika ada, tambahkan event listener untuk 'submit'
    loginForm.addEventListener('submit', async (e) => {
        // Mencegah form melakukan reload halaman
        e.preventDefault(); 
        
        const username = document.getElementById('username').value;
        const password = document.getElementById('password').value;
        const messageDiv = document.getElementById('message');

        // Tampilkan pesan loading
        messageDiv.className = '';
        messageDiv.textContent = 'Logging in...';

        try {
            // Kirim request ke API Gateway (bukan service backend)
            const response = await fetch(`${API_BASE_URL}/auth/login`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ username, password })
            });

            const data = await response.json();

            if (data.success) {
                // Jika login berhasil (dapat token)
                // Simpan token dan data user di localStorage
                localStorage.setItem('token', data.token);
                localStorage.setItem('user', JSON.stringify(data.user));
                
                messageDiv.className = 'success';
                messageDiv.textContent = 'Login successful! Redirecting...';
                
                // Tunggu 1 detik lalu arahkan ke dashboard
                setTimeout(() => {
                    window.location.href = 'dashboard.html';
                }, 1000);

            } else {
                // Jika login gagal (username/password salah)
                messageDiv.className = 'error';
                messageDiv.textContent = data.error || 'Login failed. Please check credentials.';
            }
        } catch (error) {
            // Jika API Gateway mati atau tidak terjangkau
            console.error('Login error:', error);
            messageDiv.className = 'error';
            messageDiv.textContent = 'Connection error. Unable to reach server.';
        }
    });
}