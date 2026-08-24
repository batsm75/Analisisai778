import axios from "axios";

const BASE = process.env.REACT_APP_BACKEND_URL;

export const TOKEN_KEY = "apexquant_session_token";

export const saveToken = (t) => {
  try {
    if (t) localStorage.setItem(TOKEN_KEY, t);
  } catch {
    /* storage tidak tersedia */
  }
};

export const getToken = () => {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
};

export const clearToken = () => {
  try {
    localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* ignore */
  }
};

export const api = axios.create({
  baseURL: `${BASE}/api`,
  withCredentials: true,
});

// Fallback Bearer: dipakai bila browser (terutama mobile) memblokir cookie httpOnly.
api.interceptors.request.use((config) => {
  const t = getToken();
  if (t) config.headers.Authorization = `Bearer ${t}`;
  return config;
});

export default api;
