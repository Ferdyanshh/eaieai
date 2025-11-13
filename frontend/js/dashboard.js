// DEBUG
console.log("DEBUG: frontend/js/dashboard.js VERSI 6 (fix API_BASE_URL) dimuat!");

// Alamat API Gateway
// const API_BASE_URL = 'http://localhost:3000'; // <-- BARIS INI DIHAPUS
// Variabel ini sudah didapat dari auth.js

// --- FUNGSI HELPER YANG DISALIN ---
function getToken() {
    return localStorage.getItem('token');
}
function getUser() {
    const user = localStorage.getItem('user');
    return user ? JSON.parse(user) : null;
}
function logout() {
    console.log("DEBUG: Logout() dipanggil!");
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    window.location.href = 'login.html';
}
// ---------------------------------

/**
 * Helper function untuk request yang terotentikasi
 */
async function fetchWithAuth(url, options = {}) {
    const token = getToken(); 
    const headers = {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
        ...options.headers,
    };
    
    // Kita panggil API_BASE_URL yang sudah ada dari auth.js
    const response = await fetch(`${API_BASE_URL}${url}`, { ...options, headers });

    if (response.status === 401 || response.status === 403) {
        alert('Sesi Anda telah berakhir. Silakan login kembali.');
        logout(); 
        throw new Error('Unauthorized');
    }
    return response;
}


// === Fungsi Utama Dashboard ===
document.addEventListener('DOMContentLoaded', () => {
    
    console.log("DEBUG: DOMContentLoaded event berhasil dijalankan.");
    const welcomeUserEl = document.getElementById('welcomeUser');
    
    if (welcomeUserEl) {
        console.log("DEBUG: Elemen 'welcomeUser' ditemukan.");
        
        const user = getUser(); 
        
        if (user && user.username) {
            console.log("DEBUG: User ditemukan:", user.username);
            welcomeUserEl.textContent = user.username;
        } else {
            console.error("DEBUG: User tidak ditemukan di localStorage atau username kosong.");
            welcomeUserEl.textContent = "Gagal"; 
        }

        document.getElementById('logoutButton').addEventListener('click', logout); 
        loadCounselors();
        loadAppointments();
        document.getElementById('bookingForm').addEventListener('submit', handleBooking);
        document.getElementById('counselorSelect').addEventListener('change', handleCounselorSelect);
        document.getElementById('completedAppointmentsList').addEventListener('click', (e) => {
            if (e.target.classList.contains('feedback-button')) {
                const appointmentId = e.target.dataset.id;
                handleAddFeedback(appointmentId);
            }
        });
    } else {
        console.error("FATAL ERROR: Elemen 'welcomeUser' tidak ditemukan!");
    }
});

/**
 * FITUR BARU: Menampilkan jadwal ketersediaan konselor
 */
async function handleCounselorSelect(e) {
    const counselorId = e.target.value;
    const infoDiv = document.getElementById('counselorAvailabilityInfo');
    
    if (!counselorId) {
        infoDiv.innerHTML = ''; 
        return;
    }
    
    infoDiv.innerHTML = '<p>Memuat jadwal ketersediaan...</p>';
    
    try {
        const response = await fetchWithAuth(`/api/counseling/availability/counselor/${counselorId}`);
        if (!response.ok) throw new Error('Gagal mengambil jadwal');
        
        const scheduleSlots = await response.json();
        
        if (scheduleSlots.length === 0) {
            infoDiv.innerHTML = '<h4>Jadwal Ketersediaan:</h4><p class="error">Konselor ini belum mengatur jadwal ketersediaan mereka.</p>';
            return;
        }

        const days = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"];
        let scheduleHTML = '<h4>Jadwal Ketersediaan:</h4>';
        scheduleSlots.forEach(slot => {
            const startTime = slot.start_time.slice(0, 5); 
            const endTime = slot.end_time.slice(0, 5);
            scheduleHTML += `<p><strong>${days[slot.day_of_week]}:</strong> ${startTime} - ${endTime}</p>`;
        });
        
        infoDiv.innerHTML = scheduleHTML;
        
    } catch (error) {
        console.error('Error fetching schedule:', error);
        infoDiv.innerHTML = `<p class="error">Gagal memuat jadwal. ${error.message}</p>`;
    }
}


/**
 * Memuat daftar konselor (Fitur 1)
 */
async function loadCounselors() {
    const listDiv = document.getElementById('counselorsList');
    const selectEl = document.getElementById('counselorSelect');
    
    console.log("DEBUG: Memulai loadCounselors()...");
    try {
        const response = await fetchWithAuth('/api/users?role=counselor');
        if (!response.ok) throw new Error('Gagal fetch counselors');
        
        const counselors = await response.json();
        console.log("DEBUG: Berhasil fetch data konselor:", counselors);
        
        listDiv.innerHTML = ''; 
        selectEl.innerHTML = '<option value="">-- Pilih Konselor --</option>'; 
        
        if (counselors.length === 0) {
            listDiv.innerHTML = '<p>Tidak ada konselor tersedia.</p>';
            return;
        }

        counselors.forEach(c => {
            listDiv.innerHTML += `
                <div class="list-item">
                    <p class="list-item-title">${c.name} (${c.email})</p>
                    <p class="list-item-meta">Spesialisasi: ${c.specialization || 'Belum diatur'}</p>
                    <p class="list-item-body">${c.bio || 'Tidak ada bio.'}</p>
                </div>
            `;
            
            const option = document.createElement('option');
            option.value = c.id;
            option.textContent = `${c.name} (${c.specialization || 'General'})`;
            selectEl.appendChild(option);
        });

    } catch (error) {
        console.error('Error di loadCounselors():', error);
        listDiv.innerHTML = `<p class="error">Gagal memuat konselor: ${error.message}</p>`;
    }
}

/**
 * Memuat daftar janji temu (Fitur 3)
 */
async function loadAppointments() {
    const scheduledListDiv = document.getElementById('scheduledAppointmentsList');
    const completedListDiv = document.getElementById('completedAppointmentsList');
    const user = getUser(); 
    if (!user) return;

    console.log("DEBUG: Memulai loadAppointments()...");
    try {
        const response = await fetchWithAuth(`/api/counseling/appointments?student_id=${user.id}`);
        if (!response.ok) throw new Error('Gagal fetch appointments');

        const appointments = await response.json();
        console.log("DEBUG: Berhasil fetch data appointments:", appointments);
        scheduledListDiv.innerHTML = '';
        completedListDiv.innerHTML = '';

        const scheduled = appointments.filter(a => a.status === 'scheduled');
        const completed = appointments.filter(a => a.status === 'completed' || a.status === 'canceled');

        // Tampilkan Sesi Scheduled
        if (scheduled.length === 0) {
            scheduledListDiv.innerHTML = '<p>Tidak ada janji temu yang dijadwalkan.</p>';
        } else {
            scheduled.forEach(a => {
                const sessionTime = new Date(a.session_time).toLocaleString('id-ID');
                scheduledListDiv.innerHTML += `
                    <div class="list-item">
                        <p><strong>ID Sesi: ${a.id}</strong> (Konselor ID: ${a.counselor_id})</p>
                        <p>Waktu: ${sessionTime}</p>
                    </div>
                `;
            });
        }
        
        // Tampilkan Sesi Completed (FITUR 3)
        if (completed.length === 0) {
            completedListDiv.innerHTML = '<p>Tidak ada riwayat sesi.</p>';
        } else {
            completed.forEach(a => {
                const sessionTime = new Date(a.session_time).toLocaleString('id-ID');
                const feedbackButton = a.status === 'completed' && !a.student_feedback
                    ? `<button class="feedback-button" data-id="${a.id}">Beri Feedback</button>`
                    : '';
                
                completedListDiv.innerHTML += `
                    <div class="list-item">
                        <p><strong>ID Sesi: ${a.id}</strong> (Status: ${a.status})</p>
                        <p>Waktu: ${sessionTime}</p>
                        <p class="list-item-body">Feedback Anda: ${a.student_feedback || '<i>Belum ada feedback</i>'}</p>
                        ${feedbackButton}
                    </div>
                `;
            });
        }

    } catch (error) {
        console.error('Error di loadAppointments():', error);
        scheduledListDiv.innerHTML = `<p class="error">Gagal memuat janji temu: ${error.message}</p>`;
        completedListDiv.innerHTML = `<p class="error">Gagal memuat riwayat sesi: ${error.message}</p>`;
    } 
}

/**
 * Menangani submit form booking (Fitur 2)
 */
async function handleBooking(e) {
    e.preventDefault();
    const messageDiv = document.getElementById('bookingMessage');
    const user = getUser(); 
    
    const counselorId = document.getElementById('counselorSelect').value;
    let sessionTime = document.getElementById('sessionTime').value;

    if (!counselorId || !sessionTime) {
        messageDiv.className = 'error';
        messageDiv.textContent = 'Harap pilih konselor dan waktu.';
        return;
    }
    
    sessionTime = new Date(sessionTime).toISOString().slice(0, 19);

    const bookingData = {
        student_id: user.id,
        counselor_id: parseInt(counselorId),
        session_time: sessionTime
    };
    
    messageDiv.className = '';
    messageDiv.textContent = 'Memvalidasi jadwal...';
    console.log("DEBUG: Mengirim data booking:", bookingData);

    try {
        const response = await fetchWithAuth('/api/counseling/appointments', {
            method: 'POST',
            body: JSON.stringify(bookingData)
        });
        
        const data = await response.json();
        console.log("DEBUG: Respon dari booking:", data);

        if (response.ok) { // Status 201 Created
            messageDiv.className = 'success';
            messageDiv.textContent = 'Booking berhasil!';
            document.getElementById('bookingForm').reset();
            loadAppointments();
        } else {
            messageDiv.className = 'error';
            messageDiv.textContent = `Booking gagal: ${data.message || data.error || 'Unknown error'}`;
        }
    } catch (error) {
        console.error('Error di handleBooking():', error);
        messageDiv.className = 'error';
        messageDiv.textContent = 'Terjadi kesalahan koneksi saat booking.';
    }
}

/**
 * Menangani penambahan feedback (FITUR 3)
 */
async function handleAddFeedback(appointmentId) {
    const feedback = prompt('Masukkan feedback Anda untuk sesi ini:');
    if (!feedback || feedback.trim() === '') {
        return; 
    }
    
    console.log(`DEBUG: Mengirim feedback untuk ID ${appointmentId}: ${feedback}`);
    try {
        const response = await fetchWithAuth(`/api/counseling/appointments/${appointmentId}/feedback`, {
            method: 'PUT',
            body: JSON.stringify({ feedback: feedback })
        });

        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.message || 'Gagal mengirim feedback');
        }

        alert('Feedback berhasil dikirim!');
        loadAppointments(); // Muat ulang riwayat

    } catch (error) {
        console.error('Error di handleAddFeedback():', error);
        alert(`Gagal mengirim feedback: ${error.message}`);
    }
}