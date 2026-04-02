import axios from "axios";
import { getAccessToken, refreshAccessToken, removeTokens } from "./auth";

const API_URL = process.env.REACT_APP_API_URL;

// Configuración base de Axios
const apiClient = axios.create({
  baseURL: API_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

// Interceptor de solicitudes para incluir el token
apiClient.interceptors.request.use(
  async (config) => {
    let token = getAccessToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Interceptor de respuestas para manejar expiración del token
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      const newAccessToken = await refreshAccessToken();

      if (newAccessToken) {
        apiClient.defaults.headers.common["Authorization"] = `Bearer ${newAccessToken}`;
        return apiClient(originalRequest); // Reintentar la solicitud original
      } else {
        removeTokens();
        window.location.href = "/"; // Redirigir al login si falla
      }
    }

    return Promise.reject(error);
  }
);

export default apiClient;
