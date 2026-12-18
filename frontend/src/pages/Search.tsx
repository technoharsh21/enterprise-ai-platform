import { FormEvent, useState } from "react";
import { Search, SlidersHorizontal } from "lucide-react";
import { api, getApiError } from "../lib/api";
import { Button, Card, PageHeader, Status } from "../components/ui";

export default function SearchPage(){
 const [query,setQuery]=useState("");const [mode,setMode]=useState<"hybrid"|"semantic">("hybrid");const [topK,setTopK]=useState(5);const [results,setResults]=useState<any[]>([]);const [busy,setBusy]=useState(false);const [error,setError]=useState("");
 const submit=async(e:FormEvent)=>{e.preventDefault();if(!query.trim())return;setBusy(true);setError("");try{const {data}=await api.post(mode==="hybrid"?"/api/search/hybrid":"/api/search/",{query,top_k:topK});setResults(data.results??[]);}catch(err){setError(getApiError(err));}finally{setBusy(false);}};
 return <><PageHeader title="Knowledge search" subtitle="Find relevant passages using semantic or hybrid retrieval."/><Card><form className="search-form" onSubmit={submit}><div className="search-input"><Search size={19}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search your documents..." maxLength={2000}/></div><Button type="submit" busy={busy}><Search size={16}/> Search</Button></form><div className="search-options"><label>Retrieval method <select value={mode} onChange={e=>setMode(e.target.value as any)}><option value="hybrid">Hybrid (semantic + keyword)</option><option value="semantic">Semantic</option></select></label><label>Results <select value={topK} onChange={e=>setTopK(Number(e.target.value))}>{[3,5,10,15,20].map(n=><option key={n}>{n}</option>)}</select></label><span className="option-note"><SlidersHorizontal size={14}/> Tune your retrieval</span></div>{error&&<div className="inline-error">{error}</div>}</Card>
 {results.length>0&&<div className="results-header"><b>{results.length} results</b><span>Ranked by relevance</span></div>}
 <div className="result-list">{results.map((r,i)=><Card key={r.chunk_id}><div className="result-top"><div><span className="result-rank">#{i+1}</span><b>{r.document_name}</b><small>Document #{r.document_id} · Chunk {r.chunk_index}</small></div><div className="score">{(Number(r.similarity??r.rrf_score??0)*100).toFixed(1)}<small> relevance</small></div></div><p className="result-content">{r.content}</p></Card>)}</div>
 </>;
}
