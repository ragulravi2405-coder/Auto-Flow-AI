import axios from "axios";

const DEFAULT_PROD_BACKEND = "https://auto-flow-ai-1.onrender.com/api";
const DEFAULT_LOCAL_BACKEND = "http://localhost:8000/api";

function resolveApiBaseUrl() {
  const configured = (import.meta.env.VITE_API_BASE_URL || "").trim();
  if (configured) {
    const trimmed = configured.replace(/\/+$/, "");
    return trimmed.endsWith("/api") ? trimmed : `${trimmed}/api`;
  }
  if (
    typeof window !== "undefined" &&
    !["localhost", "127.0.0.1"].includes(window.location.hostname)
  ) {
    return DEFAULT_PROD_BACKEND;
  }
  return DEFAULT_LOCAL_BACKEND;
}

export const API_BASE_URL = resolveApiBaseUrl();
export const BACKEND_ROOT_URL = API_BASE_URL.replace(/\/api\/?$/, "");

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 45000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("autoflow_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status;
    const url = error?.config?.url || "";
    const isAuthEndpoint =
      url.includes("/auth/login") || url.includes("/auth/register");

    if (status === 401 && !isAuthEndpoint) {
      localStorage.removeItem("autoflow_token");
      localStorage.removeItem("autoflow_user");
      if (window.location.pathname !== "/login") {
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

export function extractApiError(err, fallback = "Something went wrong. Please try again.") {
  const detail = err?.response?.data?.detail;
  if (typeof detail === "string" && detail.trim()) {
    return detail;
  }
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0];
    if (typeof first === "string") return first;
    if (first?.msg) {
      const field = Array.isArray(first.loc) ? first.loc[first.loc.length - 1] : "";
      return field ? `${field}: ${first.msg}` : first.msg;
    }
  }
  if (err?.code === "ECONNABORTED") {
    return "Request timed out while waking up the backend server. Please try again.";
  }
  if (!err?.response) {
    return `Cannot reach backend server (${BACKEND_ROOT_URL}). Please wait a moment and try again.`;
  }
  return fallback;
}

export async function checkBackendHealth() {
  const { data } = await axios.get(`${BACKEND_ROOT_URL}/health`, {
    timeout: 15000,
  });
  return data;
}

export default api;
