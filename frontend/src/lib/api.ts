import axios from "axios";

const API_BASE = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/+$/, "");

type TokenGetter = () => Promise<string | null>;

let _tokenGetter: TokenGetter | null = null;

export function registerTokenGetter(getter: TokenGetter | null) {
  _tokenGetter = getter;
}

export const api = axios.create({
  baseURL: API_BASE,
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use(async (config) => {
  let token: string | null = null;
  if (_tokenGetter) {
    try {
      token = await _tokenGetter();
    } catch {
      token = null;
    }
  }
  if (!token) {
    token = localStorage.getItem("auth_token");
  }
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export function getApiErrorMessage(err: unknown, fallback = "Request failed"): string {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data as { detail?: string; error?: string; message?: string } | undefined;
    return data?.detail || data?.error || data?.message || err.message || fallback;
  }
  if (err instanceof Error && err.message) {
    return err.message;
  }
  return fallback;
}

export default api;
