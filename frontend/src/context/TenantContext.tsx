import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { api } from "../lib/api";
import { useAuth } from "./AuthContext";
import type { Tenant } from "../types";

interface TenantContextValue {
  tenants: Tenant[];
  activeTenant: Tenant | null;
  setActiveTenantId: (id: number) => void;
  refreshTenants: () => Promise<void>;
}
const TenantContext = createContext<TenantContextValue | undefined>(undefined);

export function TenantProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const [tenants, setTenants] = useState<Tenant[]>([]);
  const [activeId, setActiveId] = useState<number>(() => Number(localStorage.getItem("active_tenant_id")) || 0);

  const refreshTenants = useCallback(async () => {
    if (!user) { setTenants([]); return; }
    const { data } = await api.get<Tenant[]>("/api/tenants");
    setTenants(data);
    if (data.length && !data.some(t => t.id === activeId)) {
      setActiveId(data[0].id);
      localStorage.setItem("active_tenant_id", String(data[0].id));
    }
  }, [user, activeId]);

  useEffect(() => { refreshTenants().catch(() => setTenants([])); }, [refreshTenants]);
  const setActiveTenantId = (id: number) => {
    setActiveId(id);
    localStorage.setItem("active_tenant_id", String(id));
  };
  const activeTenant = tenants.find(t => t.id === activeId) ?? tenants[0] ?? null;
  const value = useMemo(() => ({ tenants, activeTenant, setActiveTenantId, refreshTenants }),
    [tenants, activeTenant]);
  return <TenantContext.Provider value={value}>{children}</TenantContext.Provider>;
}
export function useTenant() {
  const value = useContext(TenantContext);
  if (!value) throw new Error("useTenant must be used inside TenantProvider");
  return value;
}
