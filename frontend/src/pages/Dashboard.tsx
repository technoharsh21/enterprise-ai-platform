import { useEffect, useState } from "react";
import { ArrowUpRight, Bot, CreditCard, FileText, Plus, ShieldCheck, Sparkles } from "lucide-react";
import { Link } from "react-router-dom";
import { api, getApiError } from "../lib/api";
import { useTenant } from "../context/TenantContext";
import type { DocumentItem, Invoice, PaymentApproval } from "../types";
import { Card, PageHeader, Spinner, Status } from "../components/ui";

export default function Dashboard() {
  const { activeTenant } = useTenant();
  const [docs,setDocs]=useState<DocumentItem[]>([]);
  const [invoices,setInvoices]=useState<Invoice[]>([]);
  const [payments,setPayments]=useState<PaymentApproval[]>([]);
  const [busy,setBusy]=useState(true);
  const [error,setError]=useState("");
  useEffect(()=>{ if(!activeTenant)return; let live=true; setBusy(true); Promise.allSettled([
    api.get<DocumentItem[]>("/api/documents/"),
    api.get<Invoice[]>(`/api/tenants/${activeTenant.id}/invoices?page=1&page_size=100`),
    api.get<{items:PaymentApproval[];total:number}>(`/api/tenants/${activeTenant.id}/payments?limit=100&offset=0`)
  ]).then(results=>{if(!live)return; if(results[0].status==="fulfilled")setDocs(results[0].value.data); if(results[1].status==="fulfilled")setInvoices(results[1].value.data); if(results[2].status==="fulfilled")setPayments(results[2].value.data.items); const rejected=results.find(r=>r.status==="rejected"); if(rejected?.status==="rejected")setError(getApiError(rejected.reason));}).finally(()=>live&&setBusy(false)); return()=>{live=false;};},[activeTenant]);
  const pending=invoices.filter(i=>i.status==="pending"||i.status==="overdue").length;
  const awaiting=payments.filter(p=>p.status==="pending").length;
  if(!activeTenant)return <div className="welcome-panel"><Sparkles size={28}/><h2>Welcome to Northstar</h2><p>Create your first organization to begin using your workspace.</p><Link className="btn primary" to="/organization">Create organization</Link></div>;
  return <><PageHeader title="Good to see you." subtitle={`Here's what's happening in ${activeTenant.name}.`} action={<Link className="btn primary" to="/assistant"><Sparkles size={16}/> Ask AI assistant</Link>}/>
    {error&&<div className="notice">{error} — Some dashboard metrics may be unavailable.</div>}
    {busy?<Spinner/>:<>
      <div className="metric-grid">
        <Card><div className="metric-top"><span>Total documents</span><div className="metric-icon purple"><FileText size={19}/></div></div><div className="metric-value">{docs.length}</div><div className="metric-foot">Files in your workspace</div></Card>
        <Card><div className="metric-top"><span>Invoices</span><div className="metric-icon blue"><CreditCard size={19}/></div></div><div className="metric-value">{invoices.length}</div><div className="metric-foot">{pending} need attention</div></Card>
        <Card><div className="metric-top"><span>Pending approvals</span><div className="metric-icon amber"><ShieldCheck size={19}/></div></div><div className="metric-value">{awaiting}</div><div className="metric-foot">Payment requests awaiting review</div></Card>
        <Card><div className="metric-top"><span>AI knowledge</span><div className="metric-icon green"><Bot size={19}/></div></div><div className="metric-value">Ready</div><div className="metric-foot">Ask questions across your files</div></Card>
      </div>
      <div className="section-heading"><div><h2>Workspace activity</h2><p>Your latest documents and payment requests</p></div></div>
      <div className="dashboard-columns"><Card className="table-card"><div className="card-heading"><div><h3>Recent documents</h3><p>Recently added to your workspace</p></div><Link to="/documents" className="text-link">View all <ArrowUpRight size={14}/></Link></div>
        {docs.length? <div className="simple-list">{docs.slice(0,5).map(d=><div className="simple-row" key={d.id}><div className="file-icon"><FileText size={17}/></div><div className="row-main"><b>{d.original_filename}</b><small>{new Date(d.created_at).toLocaleDateString()}</small></div><Status value={d.status}/></div>)}</div>:<div className="compact-empty">No documents yet. <Link to="/documents">Upload your first file</Link>.</div>}
      </Card><Card className="table-card"><div className="card-heading"><div><h3>Payment requests</h3><p>Latest approval activity</p></div><Link to="/payments" className="text-link">View all <ArrowUpRight size={14}/></Link></div>
        {payments.length?<div className="simple-list">{payments.slice(0,5).map(p=><div className="simple-row" key={p.id}><div className="file-icon money"><CreditCard size={17}/></div><div className="row-main"><b>Payment #{p.id} · Invoice #{p.invoice_id}</b><small>{p.currency} {p.amount}</small></div><Status value={p.status}/></div>)}</div>:<div className="compact-empty">No payment requests yet.</div>}
      </Card></div>
      <div className="quick-actions"><Link to="/documents"><Plus size={17}/> Upload a document</Link><Link to="/invoices"><Plus size={17}/> Create an invoice</Link><Link to="/assistant"><Sparkles size={17}/> Ask your knowledge base</Link></div>
    </>}
  </>;
}
