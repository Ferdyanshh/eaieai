// Muat environment variables
require('dotenv').config();

const express = require('express');
const { createProxyMiddleware } = require('http-proxy-middleware');
const cors = require('cors');
const jwt = require('jsonwebtoken');
// Kita tidak perlu bcryptjs jika kita tidak hashing password
// const bcrypt = require('bcryptjs'); 

const app = express();
const PORT = process.env.PORT || 3000;
const JWT_SECRET = process.env.JWT_SECRET;

// Middleware
app.use(cors());
app.use(express.json());

// --- Database User Sederhana (untuk Login/Register di Gateway) ---
// Menggunakan password teks biasa (sesuai perbaikan kita sebelumnya)
const users = [
  {
    id: 1, 
    username: 'mahasiswa',
    password: 'mahasiswa123', // Teks biasa
    role: 'student' 
  },
  {
    id: 2, 
    username: 'konselor',
    password: 'admin123', // Teks biasa
    role: 'counselor'
  }
];

// --- Middleware Autentikasi JWT ---
const authenticateJWT = (req, res, next) => {
  const authHeader = req.headers.authorization;
  if (!authHeader) {
    return res.status(401).json({ error: 'Access denied. No token provided.' });
  }
  const token = authHeader.split(' ')[1];
  if (!token) {
    return res.status(401).json({ error: 'Access denied. Token format invalid.' });
  }
  try {
    const decoded = jwt.verify(token, JWT_SECRET);
    req.user = decoded;
    next();
  } catch (error) {
    return res.status(403).json({ error: 'Invalid or expired token.' });
  }
};

// --- Endpoint Autentikasi (Public) ---
// Menggunakan perbandingan teks biasa (sesuai perbaikan kita sebelumnya)
app.post('/auth/login', (req, res) => { // 'async' dihapus
  const { username, password } = req.body;
  
  const user = users.find(u => u.username === username);
  if (!user) {
    return res.status(401).json({ error: 'Invalid credentials' });
  }

  // Langsung bandingkan teks biasa
  const validPassword = (password === user.password); 
  
  if (!validPassword) {
    return res.status(401).json({ error: 'Invalid credentials' });
  }

  // Buat Token
  const token = jwt.sign(
    { id: user.id, username: user.username, role: user.role },
    JWT_SECRET,
    { expiresIn: '24h' }
  );
  res.json({
    success: true,
    token: token,
    user: { id: user.id, username: user.username, role: user.role }
  });
});

// --- Proxy Setup ---
const services = {
  userService: process.env.USER_SERVICE_URL,
  counselingService: process.env.COUNSELING_SERVICE_URL
};

// --- FUNGSI PROXY YANG DIPERBAIKI ---
const createAuthProxy = (serviceName, serviceUrl) => {
  return createProxyMiddleware({
    target: serviceUrl,
    changeOrigin: true,
    pathRewrite: (path, req) => {
      
      let newPath;
      
      if (serviceName === 'users') {
        // KASUS KHUSUS:
        // /api/users -> /users
        // /api/users?role=counselor -> /users?role=counselor
        newPath = path.replace('/api/users', '/users');
      } else {
        // KASUS LAIN (counseling):
        // /api/counseling/availability -> /availability
        newPath = path.replace(`/api/${serviceName}`, '');
      }
      
      console.log(`[Proxy Rewrite] ${path} -> ${newPath}`); // Log untuk debug
      return newPath || '/';
    },
    onProxyReq: (proxyReq, req, res) => {
      // Meneruskan informasi user dari JWT ke backend service
      if (req.user) {
        proxyReq.setHeader('X-User-Id', req.user.id);
        proxyReq.setHeader('X-User-Username', req.user.username);
        proxyReq.setHeader('X-User-Role', req.user.role);
      }
    },
    onError: (err, req, res) => {
        console.error('Proxy error:', err);
        res.status(503).json({ error: 'Service unavailable.', service: serviceName });
    }
  });
};
// --- AKHIR FUNGSI YANG DIPERBAIKI ---


// --- Routing (Protected) ---
// (Panggilannya tetap sama)
app.use('/api/users', authenticateJWT, createAuthProxy('users', services.userService));
app.use('/api/counseling', authenticateJWT, createAuthProxy('counseling', services.counselingService));


// --- Rute Public ---
app.get('/health', (req, res) => res.json({ status: 'healthy' }));

app.listen(PORT, () => {
  console.log(`API Gateway with JWT running on port ${PORT}`);
  console.log(`Proxying /api/users to ${services.userService}`);
  console.log(`Proxying /api/counseling to ${services.counselingService}`);
});