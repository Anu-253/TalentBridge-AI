import {useState,useEffect,useRef} from "react";
import request from "./services/api";
import "./review.css";

export const stages={applied:"Submitted",reviewing:"In review",shortlisted:"Shortlisted",interview:"Interview",offered:"Offer extended",hired:"Hired",rejected:"Rejected"};
export function Skills({items=[]}){
  return <div className="skillSet">{items.length?items.map(s=><span key={s}>{s}</span>):"None identified"}</div>
}

export function Extraction({file,download}){
 const r=file.parsed;
 return <article className="extraction">
   <small>Résumé analysis · Version {file.version}</small>
   <h2>{file.fileName}</h2>
   <h3>{r.skills.length} skills identified</h3><Skills items={r.skills}/>
   <dl>{[["Education",r.education?.join(", ")],["Experience",r.experienceYears?r.experienceYears+" years":null],["Email",r.email],["Phone",r.phone]].map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v||"Not detected"}</dd></div>)}</dl>
   <details><summary>Extracted text preview</summary><p>{file.textPreview}</p></details>
   <div className="actionsRow"><button onClick={()=>download(file.id)}>Download résumé</button>
    <button onClick={e=>{const el=e.currentTarget.closest('article');el.classList.add("printing");window.print();el.classList.remove("printing")}}>Print / Save PDF</button>
    <a href="#/candidate/jobs">Compare with jobs →</a></div>
 </article>
}

export function Review({job,onClose,onSent}){
 const ref=useRef(null);
 const [p,set]=useState(null),[files,list]=useState([]),[id,pick]=useState(""),[error,warn]=useState(""),[busy,lock]=useState(false);
 useEffect(()=>{
   ref.current.showModal();
   let active=true;
   Promise.all([request('/candidates/me'),request('/resumes')]).then(([profile,all])=>{
    if(active){set(profile);list(all);pick(all[0]?.id||"")}
   }).catch(e=>warn(e.message));
   return ()=>{active=false};
 },[]);
 const file=files.find(f=>f.id===id);
 async function send(e){
   e.preventDefault();
   if(busy)return;
   const {coverNote,...data}=Object.fromEntries(new FormData(e.currentTarget));
   for(const key of Object.keys(data)) data[key]=data[key].trim();
   if(!data.location||data.fullName.length<2)return warn("Check your name and location.");
   if(!file){
     data.skills=data.skills.split(",").map(x=>x.trim()).filter(Boolean);
     if(!data.skills.length)return warn("Add at least one skill.");
     data.experienceYears=Number(data.experienceYears)
   }
   lock(true);warn("");
   try{
     await request('/candidates/me','PUT',data);
     await request('/applications','POST',{jobId:job.id,resumeId:id||null,profileOnly:!id,coverNote});
     onSent()
   }catch(e){warn(e.message);lock(false)}
 }
 return <dialog ref={ref} className="reviewSheet" onCancel={e=>{e.preventDefault();if(!busy)onClose()}}>
  <small>Application details</small><h2>{job.title}</h2><p>{job.company} · {job.location}</p>
  {p&&<form onSubmit={send}>
   <div className="pair"><label>Full name<input name="fullName" required defaultValue={p.fullName}/></label>
   <label>Account email<input value={p.email} readOnly/></label>
   <label>Current location<input name="location" defaultValue={p.location||""} required/></label>
   <label>Phone (optional)<input name="phone" defaultValue={p.phone||""}/></label></div>
   <label>Application source<select value={id} onChange={e=>pick(e.target.value)}>
   {files.map(f=><option key={f.id} value={f.id}>V{f.version} · {f.fileName}</option>)}<option value="">Profile only</option></select></label>
   {file?<><Skills items={file.parsed.skills}/><p>{file.parsed.experienceYears||0} years of experience detected. {file.parsed.skills.length===0&&"Choose another résumé or use your profile."}</p></>:<>
   <label>Skills, comma separated<input required name="skills" defaultValue={p.skills.join(", ")}/></label>
   <label>Years of experience<input type="number" required min="0" max="60" step="0.1" name="experienceYears" defaultValue={p.experienceYears}/></label></>}
   <a href="./workspace.html#/candidate/profile">Edit profile or upload a résumé ↗</a>
   <label>Cover note (optional)<textarea name="coverNote" maxLength={2000}/></label>
   <p>Confirming saves your profile edits first, then sends the selected version to the recruiter.</p>
   <button className="confirm" disabled={busy||file?.parsed.skills.length===0}>Confirm application</button>
  </form>}
  {error&&<p role="alert">{error}</p>}<button disabled={busy} onClick={onClose}>Cancel</button>
 </dialog>
}
