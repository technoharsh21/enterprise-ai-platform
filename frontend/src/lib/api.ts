import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";
import type { TokenResponse } from "../types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

let accessToken: string | null = null;
let refreshToken: string | null = null;
let refreshPromise: Promise<string | null> | null = null;

export function setTokens(tokens: TokenResponse | null) {
  accessToken = tokens?.access_token ?? null;
  refreshToken = tokens?.refresh_token ?? null;
  if (tokens) {
    sessionStorage.setItem("access_token", tokens.access_token);
    sessionStorage.setItem("refresh_token", tokens.refresh_token);
  } else {
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem("refresh_token");
  }
}
export function loadTokens() {
  accessToken = sessionStorage.getItem("access_token");
  refreshToken = sessionStorage.getItem("refresh_token");
}
export function clearTokens() {
  setTokens(null);
}
export function currentAccessToken() {
  return accessToken;
}

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000
});

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  if (accessToken) config.headers.Authorization = `Bearer ${accessToken}`;
  return config;
});

async function renewAccessToken(): Promise<string | null> {
  if (!refreshToken) return null;
  if (!refreshPromise) {
    refreshPromise = axios.post<TokenResponse>(
      `${API_BASE_URL}/api/auth/refresh`,
      { refresh_token: refreshToken },
      { timeout: 30000 }
    ).then(({ data }) => {
      setTokens(data);
      return data.access_token;
    }).catch(() => {
      clearTokens();
      return null;
    }).finally(() => {
      refreshPromise = null;
    });
  }
  return refreshPromise;
}

api.interceptors.response.use(
  response => response,
  async (error: AxiosError) => {
    const original = error.config as (InternalAxiosRequestConfig & { _retry?: boolean }) | undefined;
    if (error.response?.status === 401 && original && !original._retry &&
        !original.url?.includes("/api/auth/login") &&
        !original.url?.includes("/api/auth/refresh")) {
      original._retry = true;
      const token = await renewAccessToken();
      if (token) {
        original.headers.Authorization = `Bearer ${token}`;
        return api(original);
      }
      window.dispatchEvent(new Event("auth:expired"));
    }
    return Promise.reject(error);
  }
);

export function getApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) return detail.map((x: any) => x.msg).join(", ");
    return error.response?.statusText || error.message || "Request failed";
  }
  return error instanceof Error ? error.message : "Something went wrong";
}
