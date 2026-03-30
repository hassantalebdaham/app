import axios from 'axios';
import { DEFAULT_API_BASE_URL } from './apiConfig';

// Create axios instance with base URL
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || DEFAULT_API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
  },
  timeout: 10000,
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('authToken');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Token expired or invalid
      localStorage.removeItem('authToken');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// ==================== Auth API ====================

export const authAPI = {
  login: async (email, password, appLanguage = 'en') => {
    const response = await api.post(
      '/login',
      {
        email,
        password,
        preferred_language: appLanguage,
        language: appLanguage,
      },
      {
        headers: {
          'Content-Type': 'application/json',
        },
      }
    );
    return response.data;
  },

  register: async (email, password, appLanguage = 'en') => {
    const response = await api.post(
      '/register',
      {
        email,
        password,
        preferred_language: appLanguage,
        language: appLanguage,
      },
      {
        headers: {
          'Content-Type': 'application/json',
        },
      }
    );
    return response.data;
  },

  logout: () => {
    localStorage.removeItem('authToken');
    localStorage.removeItem('user');
  },
};

// ==================== Translation API ====================

export const translateAPI = {
  translate: async (text, language) => {
    const response = await api.post('/translate', { text, language });
    return response.data;
  },
};

// ==================== Users API ====================

export const usersAPI = {
  getAll: async () => {
    const response = await api.get('/api/users');
    return response.data;
  },

  getProfile: async () => {
    const response = await api.get('/api/auth/me');
    return response.data;
  },
};

export default api;
