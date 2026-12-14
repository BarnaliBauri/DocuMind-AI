
import axios from "axios";

// Central Axios client for DocuMind AI
const apiClient = axios.create({
  baseURL:
    import.meta.env.VITE_API_BASE_URL ||
    "http://127.0.0.1:8000",

  headers: {
    "Content-Type": "application/json",
  },

  timeout: 30000,
});


// Automatically attach JWT to protected requests
apiClient.interceptors.request.use(
  (config) => {
    const token = sessionStorage.getItem("documind_access_token");

    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    return config;
  },

  (error) => {
    return Promise.reject(error);
  }
);

export default apiClient;