import {useEffect,useState,useRef} from "react"
import {createPortal} from "react-dom"
import {Bell,Mail,X} from "lucide-react"
import api from "./services/api"
import {stages} from "./Review"
import "./inbox.css"

export const contact=id=>window.dispatchEvent(new CustomEvent("tb-contact",{detail:id}))
const date=t=>new Date(t).toLocaleString("en-IN",{dateStyle:"medium",timeStyle:"short"})
export function Inbox({rec}){
 const box=useRef(null)
 const [view,setView]=useState(""),[data,set]=useState({alerts:[],threads:[]}),[error,fail]=useState("")
 const unread=data.alerts.filter(a=>a.unread)
 useEffect(()=>{
   function open(e){setView(e.detail||"threads")}
   window.addEventListener("tb-contact",open)
   return ()=>window.removeEventListener("tb-contact",open)
 },[])
 useEffect(()=>{
   if(view&&!box.current.open)box.current.showModal()
   let alive=true,loading=false
   async function update(){
     if(document.hidden||loading)return
     loading=true
     try{const d=await api("/inbox");if(alive){set(d);fail("")}}
     catch(e){if(alive)fail(e.message)}finally{loading=false}
   }
   update()
   const timer=setInterval(update,view?8000:30000)
   window.addEventListener("focus",update)
   return ()=>{alive=false;clearInterval(timer);window.removeEventListener("focus",update)}
 },[view])
 async function seen(list){
   const ids=list.filter(a=>a.unread).map(a=>a.id)
   if(!ids.length)return
   try{await api("/inbox/seen","POST",{ids});set(d=>({...d,alerts:d.alerts.map(a=>ids.includes(a.id)?{...a,unread:false}:a)}))}
   catch(e){fail(e.message)}
 }
 const thread=data.threads.find(t=>t.id===view)
 const labels={...stages,message:"New message",new:"New application"}
 return <>
 <button className="tbBell" aria-label="Notifications" onClick={()=>setView("alerts")}><Bell size={19}/>{unread.length>0&&<b>{unread.length}</b>}</button>
 <button className="tbBell" aria-label="Messages" onClick={()=>setView("threads")}><Mail size={19}/></button>
 {createPortal(<dialog className="tbInbox" ref={box} onClose={()=>setView("")}>
 <div className="ibHead"><h2>{view==="alerts"?"Notifications":rec?"Candidate messages":"Contact recruiter"}</h2><button aria-label="Close inbox" onClick={()=>box.current.close()}><X size={18}/></button></div>
 {error&&<p role="alert">{error}</p>}
 {view==="alerts"?<>
 {unread.length>0&&<button onClick={()=>seen(unread)}>Mark all as read</button>}
 {!data.alerts.length&&<p>Application updates and messages will appear here.</p>}
 {data.alerts.map(a=><button className="ibRow" key={a.id} onClick={()=>{seen([a]);setView(a.thread)}}>
 <strong>{a.unread?"● ":""}{labels[a.kind]}</strong>{data.threads.find(t=>t.id===a.thread)?.label}<small>{date(a.at)}</small></button>)}</>:
 view==="threads"?<>
 <p>{rec?"Reply to candidates who applied to your openings.":"Choose an application to message the hiring team privately."}</p>
 {!data.threads.length&&<p>{rec?"No applications yet.":"You can contact a recruiter after applying."}</p>}
 {data.threads.map(t=><button className="ibRow" key={t.id} onClick={()=>{seen(data.alerts.filter(a=>a.thread===t.id));setView(t.id)}}>{t.label}<small>{stages[t.status]} · {date(t.at)}</small></button>)}</>:
 view&&<><button onClick={()=>setView("threads")}>← All conversations</button>
 {thread&&<p><strong>{thread.label}</strong> · {stages[thread.status]}</p>}
 <Conversation key={view} id={view} rec={rec}/></>}
 </dialog>,document.body)}
 </>
}
function Conversation({id,rec}){
 const [rows,set]=useState([]),[draft,edit]=useState(""),[busy,lock]=useState(false),[error,fail]=useState(""),[tick,reload]=useState(0)
 const log=useRef()
 useEffect(()=>{
   let active=true
   async function read(){try{const r=await api("/inbox/"+id);if(active)set(r)}catch(e){if(active)fail(e.message)}}
   read();const timer=setInterval(()=>{if(!document.hidden)read()},6000)
   return ()=>{active=false;clearInterval(timer)}
 },[id,tick])
 useEffect(()=>{log.current.scrollTop=log.current.scrollHeight},[rows.at(-1)?.at])
 async function send(e){
   e.preventDefault();if(busy||!draft.trim())return
   lock(true);fail("")
   try{await api("/inbox/"+id,"POST",{text:draft.trim()});edit("");reload(n=>n+1)}
   catch(e){fail(e.message)}finally{lock(false)}
 }
 return <><div role="log" ref={log} className="ibLog">
 {!rows.length&&<p>Start a conversation about this role.</p>}
 {rows.map((m,i)=><div key={i} className={m.mine?"mine":""}><small>{m.mine?"You":rec?"Candidate":"Recruiter"} · {date(m.at)}</small>{m.text}</div>)}</div>
 <form onSubmit={send}><textarea aria-label="Message text" maxLength={1200} value={draft} disabled={busy} onChange={e=>edit(e.target.value)} placeholder="Write a message…" required/>
 <button disabled={busy||!draft.trim()}>Send</button></form>{error&&<p role="alert">{error}</p>}</>
}

export function Timeline({app}){
 const path=["applied","reviewing","shortlisted","interview","offered","hired"]
 const history=app.history||[]
 const reset=history.findLastIndex(e=>e.status==="applied")
 const active=history.slice(Math.max(0,reset))
 const ended=app.status==="rejected"
 const index=ended?Math.max(0,...active.map(e=>path.indexOf(e.status))):path.indexOf(app.status)
 return <><ol className="tbSteps">{[...path,...(ended?["rejected"]:[])].map((s,i)=>{
   const event=active.findLast(e=>e.status===s)
   const done=event&&(i<=index||s==="rejected")
   return <li key={s} className={s==="rejected"?"negative":done?"done":""} aria-current={s===app.status?"step":undefined}>
   <strong>{stages[s]}</strong><small>{done?date(event.at):i<index?"Skipped":ended?"Closed":"Pending"}</small></li>
 })}</ol><details><summary>Activity history</summary>{history.map((e,i)=><p key={i}>{stages[e.status]} · {date(e.at)}</p>)}</details></>
}
