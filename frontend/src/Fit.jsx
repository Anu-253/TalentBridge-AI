import {useState,useEffect} from "react"
import api from "./services/api"
import "./fit.css"

export function Fit({job,years}){
 const m=job.match
 if(!m)return <p>Add your skills in <a href="./workspace.html#/candidate/profile">Profile</a> to compare them with this role.</p>
 const preferred=m.matchedPreferred.length+m.missingPreferred.length
 const total=m.matched.length+m.missing.length
 return <section className="tbFit">
 <strong>{m.score}% estimated fit</strong>
 <p>This compares your current profile with the opening. Recruiters decide application status separately.</p>
 {job.applied&&<p>Edits here leave your submitted application unchanged.</p>}
 {total>0&&<><b>Required skills · {m.matched.length} of {total}</b>
 <progress aria-label="Required skills covered" value={m.matched.length} max={total}/>
 <p>Matched · {m.matched.join(", ")||"None yet"}</p>
 <p>Missing · {m.missing.join(", ")||"None"}</p></>}
 {preferred>0&&<><b>Preferred skills · {m.matchedPreferred.length} of {preferred}</b>
 <p>Matched · {m.matchedPreferred.join(", ")||"None yet"}</p>
 {m.missingPreferred.length>0&&<p>Optional · {m.missingPreferred.join(", ")}</p>}</>}
 <b>Experience · {m.experienceMet?"Minimum met":"Below minimum"}</b>
 <p>{years!=null?"Your profile lists "+years+" yr. ":""}{job.experienceMin?job.experienceMin+" yr minimum.":"No minimum required."}</p>
 <details><summary>How the score is calculated</summary><p>{m.explanation}</p></details>
 </section>
}
export function ApplicationFit({id}){
 const [job,set]=useState(null),[error,fail]=useState("")
 async function load(e){
   if(!e.currentTarget.open)return
   fail("");set(null)
   try{set(await api("/jobs/"+id))}catch(e){fail(e.message)}
 }
 return <details onToggle={load}><summary>Check fit</summary>{job?<Fit job={job}/>:<p>{error||"Checking your profile…"}</p>}</details>
}
