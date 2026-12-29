import Defense,{Practice} from "./Defense"
import {useEffect,useState} from "react"
import {GitBranch, ArrowUpRight, ShieldCheck} from "lucide-react"
import api from "./services/api"
import "./passport.css"

function Evidence({project:p,privateView=false}){
 return <div className="evidence">
   <small>Public repository · {new Date(p.created).toLocaleDateString()}</small>
   <h3><a href={"https://github.com/"+p.repo+"/tree/"+p.commit} target="_blank" rel="noreferrer">{p.repo} ↗</a></h3>
   <p>Commit {p.commit.slice(0,7)} · {p.files} files indexed · {p.scanned} files inspected{p.partial?" · Partial scan":""}</p>
   <div className="proofgrid">{p.evidence.map(e=><a key={e.skill} href={e.url} target="_blank" rel="noreferrer">
     <strong>{e.skill} <ArrowUpRight size={15}/></strong><small>{e.kind} · {e.path}</small>
   </a>)}</div>
   {!p.evidence.length&&<p>No supported signals found in this sample.</p>}
   {p.practice&&<Practice summary={p.practice}/> }
   {privateView&&<div className="coach"><strong>Pip’s suggestions</strong>{p.tips.map(t=><p key={t}>{t}</p>)}</div>}
 </div>
}

export function SharedEvidence({id}){
 const [items,set]=useState(null),[err,fail]=useState("")
 return <details className="proofview" onToggle={async e=>{
   if(!e.currentTarget.open)return
   set(null);fail("")
   try{set(await api("/passport/application/"+id))}catch(e){fail(e.message)}
 }}>
 <summary>Skill Evidence Passport</summary>
 {err||(!items?"Checking shared projects…":items.length?<><p>Candidate-selected public projects. File references do not verify authorship or proficiency.</p>
 {items.map(p=><Evidence key={p.repo} project={p}/>)}</>:"No projects shared for this application.")}
 </details>
}

export default function Passport(){
 const [target,choose]=useState("")
 const [data,set]=useState(null),[apps,applications]=useState([]),[repo,type]=useState("")
 const [busy,lock]=useState(false),[error,fail]=useState(""),[notice,say]=useState("")
 useEffect(()=>{
   let mounted=true
   Promise.all([api("/passport"),api("/applications/me")]).then(([passport,rows])=>{
     if(mounted){set(passport);applications(rows.items)}
   }).catch(e=>{if(mounted)fail(e.message)})
   return ()=>{mounted=false}
 },[])
 async function action(path,method,body,message){
   if(busy)return
   lock(true);fail("");say("")
   try{set(await api("/passport"+path,method,body));say(message);if(method==="POST")type("")}
   catch(e){fail(e.message)}finally{lock(false)}
 }
 function scan(e){
   e.preventDefault()
   const name=repo.trim().toLowerCase().replace(/^https:\/\/github.com\//,"").replace(/\/$/,"")
   if(data.projects.some(p=>p.repo===name&&(p.shared.length||p.defense))&&!confirm("A new scan erases this interview and turns off project and summary sharing. Continue?"))return
   action("/scan","POST",{repository:repo.trim()},"Scan saved privately. Review the evidence before sharing.")
 }
 const skills=[...new Set(data?.projects.flatMap(p=>p.evidence.map(e=>e.skill)))]
 const role=apps.find(a=>a.id===target)?.job
 const linked=s=>skills.some(k=>k.toLowerCase()===s.toLowerCase())
 return <section className="passport">
   <article className="inspector">
    <small><GitBranch size={18}/> GitHub Intelligence Agent</small>
    <h2>Show your work</h2>
    <p>Add a public GitHub project you contributed to. Pip checks file paths and samples up to eight files for imports and dependencies. No code is run or saved.</p>
    <form onSubmit={scan}><label>Repository URL or owner/repository
    <input required maxLength={180} value={repo} onChange={e=>type(e.target.value)} placeholder="github-user/project" disabled={busy}/></label>
    <button className="solid" disabled={busy||!data||!repo.trim()}>Scan repository</button></form>
    <small>Read-only · Internet required · Up to five projects · Rescanning resets sharing</small>
   </article>
   {(busy||notice)&&<div role="status">{busy?"Updating your passport…":notice}</div>}{error&&<p role="alert">{error}</p>}
   {data&&<>
    <div className="row"><h2>Skill Evidence Passport</h2><strong>{data.projects.length} / 5 projects · {skills.length} signals</strong></div>
    <p>Links point to a specific commit. They show project evidence, not who wrote the code. Your profile and match scores stay unchanged.</p>
    {apps.length>0&&data.projects.length>0&&<article>
      <label>Compare evidence with an application
        <select value={target} onChange={e=>choose(e.target.value)}>
          <option value="">Choose a role</option>
          {apps.filter(a=>a.job).map(a=><option key={a.id} value={a.id}>{a.job.title} · {a.job.company}</option>)}
        </select>
      </label>
      {role&&<div className="coach"><strong>Required skills with matching labels</strong>
        <p>{role.requiredSkills.filter(linked).join(" · ")||"None yet"}</p>
        <strong>Still looking for evidence</strong>
        <p>{role.requiredSkills.filter(s=>!linked(s)).join(" · ")||"All labels found"}</p>
        <small>Private comparison across all your scans. Exact labels only. This does not share anything.</small>
      </div>}
    </article>}
    {data.unlinked.length>0&&<details><summary>Profile skills without an exact evidence label ({data.unlinked.length})</summary><p>{data.unlinked.join(" · ")}</p></details>}
    {!data.projects.length&&<article><ShieldCheck size={24}/> Your projects start private in TalentBridge. Choose which application can see each report after scanning.</article>}
    {data.projects.map(p=><article key={p.id}>
      <Evidence project={p} privateView/>
      <Defense project={p} apps={apps} locked={busy} lock={lock} update={defense=>set(old=>({...old,projects:old.projects.map(item=>item.id===p.id?{...item,defense}:item)}))}/>
      <details className="proofview"><summary>Manage sharing · {p.shared.length} applications</summary>
        <p>Share this repository link and evidence with the recruiter for a specific application. You can revoke access here. Public links remain accessible on GitHub.</p>
        {!apps.length&&<p>Apply to a job first to enable sharing.</p>}
        {apps.map(a=>{const shared=p.shared.includes(a.id);return <div key={a.id} className="row">
          <span>{a.job?.title||"Previous role"} · {a.job?.company||a.id}</span>
          <button disabled={busy} onClick={()=>action("/"+p.id+"/share/"+a.id,"PUT",{shared:!shared},shared?"Sharing stopped.":"Shared with this recruiter.")}>{shared?"Revoke access":"Share project"}</button>
        </div>})}
      </details>
      <button disabled={busy} onClick={()=>{if(confirm("Remove this project, delete its interview and revoke sharing?"))action("/"+p.id,"DELETE",undefined,"Report removed.")}}>Remove project</button>
    </article>)}
   </>}
 </section>
}
