import axios from 'axios';

// Vercel builds must call the hosted API even if VITE_API_URL was not configured.
// Local development keeps using the local Flask server.
const defaultApiURL = import.meta.env.DEV
  ? 'http://localhost:5000/api'
  : 'https://milk-dairy-management-72ik.onrender.com/api';
const baseURL = import.meta.env.VITE_API_URL || defaultApiURL;
export const apiClient = axios.create({ baseURL, timeout: 15000 });

apiClient.interceptors.request.use((config) => {
  const token = sessionStorage.getItem('token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  if (config.data && !(config.data instanceof FormData)) config.headers['Content-Type'] = 'application/json';
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    const hasToken = Boolean(sessionStorage.getItem('token'));
    if (status === 401 && hasToken) {
      // JWTs live only for this tab session. Clear stale credentials immediately and
      // let AuthProvider move the user back to sign-in without redirecting on 403.
      sessionStorage.removeItem('token');
      sessionStorage.removeItem('user');
      window.dispatchEvent(new Event('dairyflow:session-expired'));
    }
    const payload = error.response?.data;
    const validation = payload?.errors;
    const validationMessage = validation && typeof validation === 'object'
      ? Object.entries(validation).map(([field, messages]) => `${field}: ${Array.isArray(messages) ? messages.join(', ') : messages}`).join('; ')
      : '';
    const message = payload?.error || payload?.message || validationMessage
      || (!error.response
        ? 'Network error: the API could not be reached. Check the API URL and CORS configuration.'
        : error.message || 'The request could not be completed.');
    const apiError = new Error(message);
    apiError.status = status;
    return Promise.reject(apiError);
  },
);

export const api = {
  get: async (path, config) => (await apiClient.get(path, config)).data,
  post: async (path, body, config) => (await apiClient.post(path, body, config)).data,
  put: async (path, body, config) => (await apiClient.put(path, body, config)).data,
  patch: async (path, body, config) => (await apiClient.patch(path, body, config)).data,
  delete: async (path, config) => (await apiClient.delete(path, config)).data,
  download: async (path, filename, config) => {
    const response = await apiClient.get(path, { ...config, responseType: 'blob' });
    const url = URL.createObjectURL(response.data);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  },
};

export function newIdempotencyKey() {
  return globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}
