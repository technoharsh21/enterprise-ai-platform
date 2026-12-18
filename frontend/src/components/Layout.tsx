import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity, Bot, Building2, ChevronDown, CircleHelp, CreditCard, FileText,
  LayoutDashboard, LogOut, Search, Settings, ShieldCheck, Users, BookOpen
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useTenant } from "../context/TenantContext";

const links = [
  { to: "/", label: "Overview", icon: LayoutDashboard, end: true },
  { to: "/assistant", label: "AI assistant", icon: Bot },
  { to: "/documents", label: "Documents", icon: FileText },
  { to: "/search", label: "Knowledge search", icon: Search },
  { to: "/knowledge", label: "Knowledge items", icon: BookOpen },
  { to: "/invoices", label: "Invoices", icon: CreditCard },
  { to: "/payments", label: "Payment approvals", icon: ShieldCheck },
  { to: "/team", label: "Team members", icon: Users },
  { to: "/organization", label: "Organization", icon: Building2 }
];

export default function Layout() {
  const { user, logout } = useAuth();
  const { tenants, activeTenant, setActiveTenantId } = useTenant();
  const navigate = useNavigate();
  const onLogout = async () => { await logout(); navigate("/login"); };
  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark">N</div><div><b>northstar</b><small>AI WORKSPACE</small></div></div>
      <div className="workspace-label">WORKSPACE</div>
      <div className="tenant-select">
        <Building2 size={17}/>
        <select aria-label="Select organization" value={activeTenant?.id ?? ""} onChange={e => setActiveTenantId(Number(e.target.value))}>
          {tenants.map(t => <option key={t.id} value={t.id}>{t.name}</option>)}
        </select><ChevronDown size={14}/>
      </div>
      <nav className="nav">
        <div className="nav-label">PLATFORM</div>
        {links.slice(0, 5).map(({to,label,icon:Icon,end}) => <NavLink key={to} to={to} end={end} className={({isActive}) => `nav-link ${isActive ? "active" : ""}`}><Icon size={18}/><span>{label}</span></NavLink>)}
        <div className="nav-label space-top">WORKFLOWS</div>
        {links.slice(5).map(({to,label,icon:Icon}) => <NavLink key={to} to={to} className={({isActive}) => `nav-link ${isActive ? "active" : ""}`}><Icon size={18}/><span>{label}</span></NavLink>)}
      </nav>
      <div className="sidebar-bottom">
        <div className="help-link"><CircleHelp size={17}/> Help & support</div>
        <div className="user-card"><div className="avatar">{user?.email?.[0]?.toUpperCase() ?? "U"}</div><div className="user-meta"><b>{user?.email ?? "User"}</b><small>Workspace account</small></div><button title="Log out" className="icon-button" onClick={onLogout}><LogOut size={17}/></button></div>
      </div>
    </aside>
    <main className="main-area">
      <header className="topbar"><div className="crumb">Workspace <span>/</span> <b>{activeTenant?.name ?? "Select organization"}</b></div><div className="topbar-right"><span className="live-dot"/> All systems operational <div className="avatar small">{user?.email?.[0]?.toUpperCase() ?? "U"}</div></div></header>
      <div className="content"><Outlet/></div>
    </main>
  </div>;
}
