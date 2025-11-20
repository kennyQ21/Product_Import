// API Configuration
// Update this URL with your deployed backend API URL
const API_BASE_URL = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
    ? 'http://localhost:8000'
    : 'https://your-backend-api.onrender.com';  // Replace with your actual backend URL

console.log('API Base URL:', API_BASE_URL);
