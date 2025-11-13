# Proyek UTS IAE/EAI: Microservice Counseling System (v2)

Implementasi proyek microservice untuk sistem konseling dengan fitur lengkap.

## Arsitektur

1.  **`api-gateway/` (Node.js)**: Menangani autentikasi (JWT) dan routing.
2.  **`user-service/` (Python/Flask)**: Mengelola data User (mahasiswa & konselor) termasuk profil.
3.  **`counseling-service/` (Python/Flask)**: Mengelola Appointment, Ketersediaan (Availability), dan Catatan Sesi.
4.  **`frontend/` (HTML/JS/CSS)**: Klien untuk mengonsumsi API.

## Fitur Utama

-   Autentikasi Pengguna (Login)
-   **Profil Konselor:** Konselor memiliki spesialisasi dan bio.
-   **Manajemen Ketersediaan:** Konselor dapat mengatur jadwal ketersediaan mereka.
-   **Booking Cerdas:** Mahasiswa hanya bisa booking jika konselor tersedia dan belum ada jadwal lain.
-   **Catatan Sesi:** Konselor dapat menambah catatan pasca-sesi, dan mahasiswa bisa memberi feedback.

## Cara Menjalankan

(Ikuti instruksi dari `README.md` sebelumnya untuk setup dan menjalankan 3 terminal)

1.  **Terminal 1:** `cd user-service && python app.py`
2.  **Terminal 2:** `cd counseling-service && python app.py`
3.  **Terminal 3:** `cd api-gateway && npm run dev`
4.  **Browser:** Buka file `frontend/login.html`.