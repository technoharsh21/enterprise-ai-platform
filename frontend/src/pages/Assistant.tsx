import { FormEvent, useState } from "react";
import { Bot, Send, Sparkles, UserRound } from "lucide-react";
import { api, getApiError } from "../lib/api";
import type { RagResponse } from "../types";
import { Button, Card, PageHeader } from "../components/ui";

type Message={role:"user"|"assistant";text:string;sources?:RagResponse["sources"];};
export default function Assistant(){
  const [messages,setMessages]=useState<Message[]>([{role:"assistant",text:"Hello! I'm your knowledge assistant. Ask a question about the documents in your workspace, and I'll retrieve relevant information with source references."}]);
  const [question,setQuestion]=useState(""); const [busy,setBusy]=useState(false); const [error,setError]=useState("");
  const ask=async(e:FormEvent)=>{e.preventDefault();if(!question.trim()||busy)return;const q=question.trim();setQuestion("");setError("");setMessages(m=>[...m,{role:"user",text:q}]);setBusy(true);try{const {data}=await api.post<RagResponse>("/api/rag/ask",{question:q,top_k:5});setMessages(m=>[...m,{role:"assistant",text:data.answer,sources:data.sources}]);}catch(err){setError(getApiError(err));}finally{setBusy(false);}};
  return <><PageHeader title="AI knowledge assistant" subtitle="Ask questions and get answers grounded in your uploaded documents."/>
    <Card className="chat-card"><div className="chat-top"><div className="chat-avatar"><Bot size={19}/></div><div><b>Northstar AI</b><small><span className="live-dot"/> Connected to your knowledge base</small></div><span className="model-pill">RAG · TOP 5</span></div>
      <div className="chat-messages">{messages.map((m,i)=><div className={`message ${m.role}`} key={i}><div className="message-avatar">{m.role==="assistant"?<Bot size={17}/>:<UserRound size={17}/>}</div><div className="message-body"><div className="message-name">{m.role==="assistant"?"Northstar AI":"You"}</div><div className="message-text">{m.text}</div>{m.sources?.length? <div className="sources"><b>Sources</b>{m.sources.map((s,j)=><div className="source-item" key={`${s.chunk_id}-${j}`}><span>{j+1}</span><div><b>{s.document_name}</b><small>Chunk {s.chunk_index} · Similarity {(s.similarity*100).toFixed(1)}%</small></div></div>)}</div>:null}</div></div>)}{busy&&<div className="message assistant"><div className="message-avatar"><Bot size={17}/></div><div className="typing"><i/><i/><i/></div></div>}</div>
      {error&&<div className="inline-error">{error}</div>}
      <form className="chat-composer" onSubmit={ask}><input value={question} onChange={e=>setQuestion(e.target.value)} placeholder="Ask anything about your documents..." maxLength={2000}/><Button type="submit" busy={busy} disabled={!question.trim()}><Send size={16}/> Send</Button></form><div className="chat-disclaimer"><Sparkles size={13}/> AI responses may contain mistakes. Verify important information against the cited sources.</div>
    </Card>
  </>;
}
