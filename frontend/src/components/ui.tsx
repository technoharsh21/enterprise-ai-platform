import type { ReactNode, ButtonHTMLAttributes, InputHTMLAttributes } from "react";
import { LoaderCircle } from "lucide-react";

export function Button({ children, busy, variant = "primary", ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { busy?: boolean; variant?: "primary" | "secondary" | "danger" | "ghost" }) {
  return <button className={`btn ${variant}`} disabled={props.disabled || busy} {...props}>
    {busy && <LoaderCircle size={16} className="spin" />}{children}
  </button>;
}
export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <section className={`card ${className}`}>{children}</section>;
}
export function Field({ label, ...props }: InputHTMLAttributes<HTMLInputElement> & { label: string }) {
  return <label className="field"><span>{label}</span><input {...props} /></label>;
}
export function PageHeader({ title, subtitle, action }: { title: string; subtitle: string; action?: ReactNode }) {
  return <div className="page-header"><div><h1>{title}</h1><p>{subtitle}</p></div>{action}</div>;
}
export function Empty({ title, detail }: { title: string; detail: string }) {
  return <div className="empty"><div className="empty-icon">✦</div><strong>{title}</strong><span>{detail}</span></div>;
}
export function Status({ value }: { value: string }) {
  const v = value.toLowerCase();
  return <span className={`status ${v}`}>{value.replaceAll("_", " ")}</span>;
}
export function Spinner() { return <div className="spinner-wrap"><LoaderCircle className="spin" size={26}/></div>; }
export function ErrorBanner({ message }: { message: string }) { return message ? <div className="error-banner">{message}</div> : null; }
