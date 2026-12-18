import { FormEvent, useEffect, useState } from "react";
import { BookOpen, Pencil, Plus, Trash2 } from "lucide-react";
import { api, getApiError } from "../lib/api";
import type { KnowledgeItem } from "../types";
import { Button, Card, Empty, ErrorBanner, Field, PageHeader, Spinner } from "../components/ui";

export default function Knowledge(){
 const [items,setItems]=useState<KnowledgeItem[]>([]);const [busy,setBusy]=useState(true);const [error,setError]=useState("");const [title,setTitle]=useState("");const [content,setContent]=useState("");const [editing,setEditing]=useState<number|null>(null);const [saving,setSaving]=useState(false);
 const load=async()=>{setBusy(true);try{const {data}=await api.get("/api/knowledge/?skip=0&limit=100");setItems(data.items??[]);}catch(e){setError(getApiError(e));}finally{setBusy(false);}};
 useEffect(()=>{load();},[]);
 const reset=()=>{setTitle("");setContent("");setEditing(null);};
 const save=async(e:FormEvent)=>{e.preventDefault();setSaving(true);setError("");try{if(editing)await api.put(`/api/knowledge/${editing}`,{title,content});else await api.post("/api/knowledge/",{title,content});reset();await load();}catch(e){setError(getApiError(e));}finally{setSaving(false);}};
 const edit=(x:KnowledgeItem)=>{setEditing(x.id);setTitle(x.title);setContent(x.content);window.scrollTo({top:0,behavior:"smooth"});};
 const remove=async(id:number)=>{if(!confirm("Delete this knowledge item?"))return;try{await api.delete(`/api/knowledge/${id}`);setItems(x=>x.filter(i=>i.id!==id));}catch(e){setError(getApiError(e));}};
 return <><PageHeader title="Knowledge items" subtitle="Manage standalone knowledge entries available in your workspace."/><ErrorBanner message={error}/><Card><div className="card-heading"><div><h3>{editing?"Edit knowledge item":"Create knowledge item"}</h3><p>Keep useful company knowledge organized.</p></div></div><form className="stack-form" onSubmit={save}><Field label="Title" value={title} onChange={e=>setTitle(e.target.value)} minLength={3} maxLength={255} required placeholder="e.g. Employee expense policy"/><label className="field"><span>Content</span><textarea value={content} onChange={e=>setContent(e.target.value)} required minLength={10} rows={5} placeholder="Write the knowledge content..."/></label><div className="form-actions"><Button type="submit" busy={saving}>{editing?"Save changes":"Add knowledge"}</Button>{editing&&<Button type="button" variant="secondary" onClick={reset}>Cancel</Button>}</div></form></Card><div className="section-heading"><div><h2>Saved knowledge</h2><p>{items.length} entries</p></div></div>{busy?<Spinner/>:items.length?<div className="knowledge-grid">{items.map(x=><Card key={x.id}><div className="knowledge-title"><div className="file-icon"><BookOpen size={17}/></div><b>{x.title}</b></div><p>{x.content}</p><div className="knowledge-actions"><button onClick={()=>edit(x)}><Pencil size={15}/> Edit</button><button className="danger-text" onClick={()=>remove(x.id)}><Trash2 size={15}/> Delete</button></div></Card>)}</div>:<Empty title="No knowledge entries" detail="Create your first knowledge item above."/>}</>;
}
