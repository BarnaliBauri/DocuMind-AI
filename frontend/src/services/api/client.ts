
import axios from "axios";
import { handleUnauthorizedSession } from "./authEvents";

const TOKEN_KEY = "documind_access_token";

const apiClient = axios.create({
  baseURL:
    import.meta.env.VITE_API_BASE_URL ||
    "http://127.0.0.1:8000",
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 30000,
});

// Attach the authentication token to outgoing requests.
apiClient.interceptors.request.use(
  (config) => {
    const token =
      sessionStorage.getItem(TOKEN_KEY) ||
      localStorage.getItem(TOKEN_KEY);

    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    return config;
  },
  (error) => Promise.reject(error)
);

// Handle expired or invalid authentication sessions.
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    const requestUrl = error.config?.url || "";

    const isPublicAuthRequest =
      requestUrl.includes("/api/auth/login") ||
      requestUrl.includes("/api/auth/register");

    const hasStoredToken =
      Boolean(sessionStorage.getItem(TOKEN_KEY)) ||
      Boolean(localStorage.getItem(TOKEN_KEY));

    if (
      status === 401 &&
      !isPublicAuthRequest &&
      hasStoredToken
    ) {
      localStorage.removeItem(TOKEN_KEY);
      sessionStorage.removeItem(TOKEN_KEY);

      handleUnauthorizedSession();
    }

    return Promise.reject(error);
  }
);

export default apiClient;