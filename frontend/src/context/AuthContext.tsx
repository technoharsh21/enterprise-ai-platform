import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { api, clearTokens, getApiError, loadTokens, setTokens } from "../lib/api";
import type { TokenResponse, User } from "../types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  reloadMe: () => Promise<void>;
}
const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const reloadMe = useCallback(async () => {
    const { data } = await api.get<User>("/api/auth/me");
    setUser(data);
  }, []);

  useEffect(() => {
    loadTokens();
    const onExpired = () => { clearTokens(); setUser(null); };
    window.addEventListener("auth:expired", onExpired);
    (async () => {
      if (sessionStorage.getItem("access_token") || sessionStorage.getItem("refresh_token")) {
        try { await reloadMe(); } catch { setUser(null); }
      }
      setLoading(false);
    })();
    return () => window.removeEventListener("auth:expired", onExpired);
  }, [reloadMe]);

  const login = async (email: string, password: string) => {
    const { data } = await api.post<TokenResponse>("/api/auth/login", { email, password });
    setTokens(data);
    await reloadMe();
  };
  const register = async (email: string, password: string) => {
    await api.post("/api/auth/register", { email, password });
    await login(email, password);
  };
  const logout = async () => {
    const token = sessionStorage.getItem("refresh_token");
    try { if (token) await api.post("/api/auth/logout", { refresh_token: token }); }
    finally { clearTokens(); setUser(null); }
  };

  const value = useMemo(() => ({ user, loading, login, register, logout, reloadMe }),
    [user, loading]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}
