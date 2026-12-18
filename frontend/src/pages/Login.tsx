import { FormEvent, useState } from "react";
import { BrainCircuit, Eye, EyeOff, LockKeyhole, Mail } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { getApiError } from "../lib/api";
import { Button, ErrorBanner } from "../components/ui";

export default function Login() {
  const { login, register } = useAuth();
  const [mode, setMode] = useState<"login"|"register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const submit = async (e: FormEvent) => {
    e.preventDefault(); setBusy(true); setError("");
    try { mode === "login" ? await login(email, password) : await register(email, password); navigate("/"); }
    catch (err) { setError(getApiError(err)); } finally { setBusy(false); }
  };
  return <div className="auth-screen">
    <div className="auth-left"><div className="brand light"><div className="brand-mark">N</div><div><b>northstar</b><small>AI WORKSPACE</small></div></div><div className="auth-pitch"><div className="eyebrow">INTELLIGENCE, IN MOTION</div><h1>Your knowledge.<br/><em>Working smarter.</em></h1><p>Bring your documents, decisions and workflows together in one intelligent workspace.</p><div className="auth-proof"><span>✦</span> Secure, tenant-aware AI workspace</div></div><div className="auth-footer">ENTERPRISE AI KNOWLEDGE PLATFORM <span>© 2026</span></div></div>
    <div className="auth-right"><form className="auth-form" onSubmit={submit}><div className="mobile-brand">NORTHSTAR / AI WORKSPACE</div><div className="auth-icon"><BrainCircuit size={24}/></div><h2>{mode === "login" ? "Welcome back" : "Create your account"}</h2><p className="muted">{mode === "login" ? "Enter your details to access your workspace." : "Create an account to get started."}</p>
      <ErrorBanner message={error}/>
      <label className="field"><span>Email address</span><div className="input-icon"><Mail size={17}/><input type="email" value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@company.com" required autoComplete="email"/></div></label>
      <label className="field"><span>Password</span><div className="input-icon"><LockKeyhole size={17}/><input type={show?"text":"password"} value={password} onChange={e=>setPassword(e.target.value)} placeholder="Enter your password" required minLength={8} autoComplete={mode==="login"?"current-password":"new-password"}/><button type="button" className="password-toggle" onClick={()=>setShow(!show)}>{show?<EyeOff size={17}/>:<Eye size={17}/>}</button></div></label>
      <Button type="submit" busy={busy} className="full-width"> {mode==="login"?"Sign in to workspace":"Create account"} <span>→</span></Button>
      <div className="auth-switch">{mode==="login"?"New to Northstar?":"Already have an account?"} <button type="button" onClick={()=>{setMode(mode==="login"?"register":"login");setError("");}}>{mode==="login"?"Create account":"Sign in"}</button></div>
      <div className="auth-secure"> <LockKeyhole size={13}/> Your connection is protected with secure authentication.</div>
    </form></div>
  </div>;
}
