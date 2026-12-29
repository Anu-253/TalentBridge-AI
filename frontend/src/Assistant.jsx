import {locations} from "./locations"
import Talk from "./Talk"
import Voice from "./Voice"
import {useEffect,useRef,useState} from "react"
import {createPortal} from "react-dom"
import {ArrowUp,X,RotateCcw} from "lucide-react"
import api from "./services/api"
import "./assistant.css"

function PipFace(){
 return <svg aria-hidden="true" width="28" height="28" viewBox="0 0 32 32" fill="none">
 <path d="M16 9V5" stroke="currentColor" strokeWidth="2"/><circle cx="16" cy="4" r="2.5" fill="#f6b24d"/>
 <rect x="2" y="8" width="28" height="21" rx="10" fill="#b9f1de" stroke="#145e58"/>
 <rect x="5" y="11" width="22" height="14" rx="7" fill="#153846"/>
 <path d="M10 16v2m12-2v2M14 20q2 2 4 0" stroke="white" strokeLinecap="round" strokeWidth="2"/>
 </svg>
}
const labels={updates:"Application updates",openings:"Roles to explore",gaps:"Skills to check",queue:"Awaiting first review",pipeline:"Hiring activity",why:"Match breakdown",people:"Matching applicants"}
const suggestions = [
 ["Find jobs near me","What skills am I missing?","Explain my match","My applications"],
 ["Who needs review?","Show my pipeline","Applicants with Python and SQL","Daily brief"]
]
function interpret(text,rec,last){
 const q=text.trim().replace(/[?!.]+$/,"").replace(/^(?:(?:hi|hello|hey)(?: pip)?[,! ]+|pip[, ]+|would you |please |can you |could you |i(?:’|')m looking for |i am looking for )+/i,"")
 if(/\b(reject|hire|submit|delete|apply for|shortlist them|email them)\b/i.test(q))return {reply:"I can look up information. You’ll need to confirm decisions yourself in Jobs."}
 if(/^(hi|hey|hello|help|thanks|thank you)$/i.test(q))return {reply:"Choose a suggestion below, or type a role and city. Try “"+(rec?"Show my pipeline in Bengaluru":"Python jobs in Bengaluru")+"”."}
 if(/daily|brief|overview/i.test(q))return {focus:"brief"}
 const follow=/^(and |what about |how about |only |in |there|why|explain|what skills|what should i learn|what am i missing)/i.test(q)
 const prior=!rec && last?.focus==="openings"?last:null
 if(prior && /^(clear filters|all locations|any city)$/i.test(q))
   return {...prior,location:"",...(/^clear/i.test(q)?{remote:false,fresher:false}:{})}
 const cityOnly=q.replace(/^(?:(?:what|how) about |and |only |instead |in )+/i,"").replace(/ instead$/i,"")
 if(locations([]).concat(["Bangalore","Mysore","Gurgaon"]).some(c=>c.toLowerCase()===cityOnly.toLowerCase()))
   return {focus:["people","pipeline","queue","openings","gaps","why"].includes(last?.focus)?last.focus:rec?"pipeline":"openings",remote:!!prior?.remote,fresher:!!prior?.fresher,location:cityOnly,keyword:last?.keyword||"",skills:last?.skills||[]}
 const skillIn=/\b(?:jobs?|roles?|openings?|positions?)\s+in\s+(python|java|sql|react|javascript|c\+\+|c#|machine learning|data science|devops|aws)(?=\s+in\s+|$)/i
 const remote=!rec && /\b(remote|work from home|wfh)\b/i.test(q)
 const fresher=!rec && /\b(freshers?|entry[ -]level|no experience)\b/i.test(q)
 const search=rec?q.replace(skillIn,"$1 jobs"):q.replace(skillIn,"$1 jobs").replace(/\b(remote|work from home|wfh|freshers?|entry[ -]level|no experience)\b/gi," ").replace(/\s+/g," ").trim()
 let location=search.match(/\bin\s+([\p{L} .-]+)$/iu)?.[1]?.trim()||""
 let term=search.replace(/\bin\s+[\p{L} .-]+$/iu,"").trim()
 let focus=rec?(/review|pending|unseen|untouched/i.test(q)?"queue":/applicants?|candidates?|who (has|knows)/i.test(q)?"people":/pipeline|hiring|jobs|roles|opening/i.test(q)?"pipeline":null):
 /applications?|applied|updates?|status/i.test(q)?"updates":/skill gap|missing|learn|improve|skills to|gap|what skills/i.test(q)?"gaps":/why|explain|breakdown|score/i.test(q)?"why":/jobs?|roles?|openings?|opportunities|positions?|vacancies|find|show|matches/i.test(q)?"openings":null
 if(!focus && follow && last)focus=last.focus
 if(!focus&&(remote||fresher))focus="openings"
 if(!focus)return {reply:"I didn’t catch that. Try “"+(rec?"Who needs review?” or “Applicants with SQL”":"Find Python jobs in Bengaluru” or “Explain my match”")+"."}
 let skills=[]
 if(focus==="people"){
   const raw=term.split(/\b(?:with|know|knows|have|has|skilled in)\b/i)[1]
   skills=raw?raw.split(/,|\band\b/i).map(x=>x.trim()).filter(Boolean):follow?last?.skills||[]:[]
   term=""
 }else if(["gaps","why","pipeline","queue"].includes(focus)){
   term=term.split(/\bfor\s+/i)[1]||""
 }else{
   term=term.replace(/\b(?:related to|based on|involving|using|looking for|some|positions?|vacancies|that require|requiring|around|about|please|can you|could you|would you)\b/gi," ").replace(/\b(please|show|me|my|find|search|for|jobs?|openings?|opportunities|roles?|matches|any|available|near|what about|how about|only|with|notify|watch|when|there|are|new|the|latest|all)\b/gi," ").replace(/\s+/g," ").trim()
 }
 if(focus==="openings"){
   term=term.replace(/^and\s+|\s+and$|^and$/gi,"").trim()
   const refine=prior&&(follow||!term&&(remote||fresher))
   return {focus,keyword:term||(refine?prior.keyword:""),location:location||(refine?prior.location:""),
     remote:remote||!!(refine&&prior.remote),fresher:fresher||!!(refine&&prior.fresher)}
 }
 if(/^(those|these|them|those jobs|these roles|those roles|that job)$/i.test(term))term=""
 if(focus==="updates")return {focus}
 return {focus,keyword:term||(follow?last?.keyword:"")||"",location:location||(follow?last?.location:"")||"",skills}
}
export default function Assistant({rec,link,uid,targetJob}){
 const [talk,setTalk]=useState(false)
 const [listening,setListening]=useState(false),[voiceNote,notice]=useState("")
 const store="tb-chat-"+uid
 const [mode,setMode]=useState(""),[pending,prompt]=useState("")
 const [open,toggle]=useState(false),[text,type]=useState(""),[busy,wait]=useState(false)
 const [messages,set]=useState(()=>JSON.parse(sessionStorage.getItem(store)||"[]"))
 const [watch,track]=useState(null),[unread,flag]=useState(false)
 const feed=useRef(),field=useRef(),launch=useRef()
 const title=rec?"Hiring assistant":"Career assistant"
 const last=messages.findLast(m=>m.goal)
 function add(item){set(old=>[...old,item].slice(-10))}
 function close(){notice("");toggle(false);launch.current?.focus()}
 useEffect(()=>{
   if(messages.length)sessionStorage.setItem(store,JSON.stringify(messages))
   else sessionStorage.removeItem(store)
   if(open)feed.current.scrollTop=feed.current.scrollHeight
 },[messages,open,store,busy])
 useEffect(()=>{if(open){field.current?.focus();flag(false)}},[open])
 useEffect(()=>{
   if(!watch)return
   let live=true,running=false
   const timer=setInterval(async()=>{
     if(document.hidden||running)return
     running=true
     try{
       const data=await api("/agents/run","POST",watch.goal)
       if(live&&JSON.stringify(data.checks)!==JSON.stringify(watch.checks)){
         const item={...watch,checks:data.checks,question:"New activity"}
         add(item);track(item);flag(!open)
       }
     }catch{if(live){track(null);add({reply:"Monitoring stopped. Please check your connection."})}}
     finally{running=false}
   },60000)
   return ()=>{live=false;clearInterval(timer)}
 },[watch,open])
 async function send(question){
   if(!question.trim()||busy||listening)return
   notice("")
   const start=performance.now()
   let next
   const add=item=>{next=item;return item}
   type("");wait(true);prompt(question)
   try{
     if(/\b(?:voice|speaking|talking)\b/i.test(question)&&/don.t like|dont like|do not like|hate|stop|mute|turn off|change|dislike|annoying/i.test(question)){
       setMode("Voice preferences")
       return add({question,endVoice:true,reply:"I’ll switch to text. You can keep typing here, or use the small microphone to dictate without hearing a spoken reply."})
     }
     const q=question.trim().toLowerCase()
     if(!rec&&/\b(my experience|experience (?:did i save|have i saved|do i have|on my profile))\b/.test(q)&&/saved|profile|how much|check|show|what.s/.test(q)){
       setMode("Profile")
       const profile=await api("/candidates/me")
       return add({question,reply:"Your saved experience is "+profile.experienceYears+(profile.experienceYears===1?" year.":" years.")+" You can update it under Jobs for you on the dashboard.",action:"Profile"})
     }
     const priorHelp=messages.findLast(m=>m.question)?.applicationHelp
     if(!rec && (/\b(help|track|check|where|update|progress|what.*next|heard back|status)\b.*\b(applied|applications?)\b|\bapplication\b.*\b(help|status|next|progress)\b|i (?:just )?applied|haven.t heard back/.test(q)||priorHelp&&/^(what now|now what|what.*next|and now|how long)/.test(q))){
       setMode("Application guidance")
       const {items}=await api("/applications/me")
       const selected=items.find(a=>a.job?.title&&q.includes(a.job.title.toLowerCase()))||items[0]
       if(!selected)return add({question,reply:"You haven’t applied yet. Open Jobs, choose Apply, check your résumé and confirm. Which role are you interested in?"})
       const answer={
         applied:"Your application went through. The recruiter hasn’t recorded a review yet. You can send a short follow-up from Applications.",
         reviewing:"The recruiter has started reviewing your application. Keep an eye on your bell for the next update.",
         shortlisted:"You’ve been shortlisted. Prepare one example of your work and ask the recruiter about the next round.",
         interview:"You’re at the interview stage. Confirm the date and format with the hiring team.",
         offered:"The recruiter marked an offer as extended. Ask for the written terms and response deadline.",
         hired:"The hiring team marked you as hired. Check with them about your start date and onboarding.",
         rejected:"The team didn’t move forward this time. You can ask for feedback or explore another role."
       }[selected.status]
       const title=selected.job?.title||"Your application"
       return add({question,applicationHelp:true,roleId:selected.jobId,reply:title+" — "+answer+(items.length>1?" You have "+items.length+" applications. Open the tracker to check the others.":""),action:"Applications"})
     }
     if(!rec&&/how (?:can|do|should) i apply|help me apply/.test(q))return add({question,reply:"Pick a role and select Apply. Choose your résumé or profile, add a short note, then confirm. You can track it in Applications.",action:"Jobs"})
     if(!rec&&/\b(contact|message|reach|talk to|follow up with)\b.*\b(recruiter|hiring team|them)\b/.test(q))return add({question,reply:"Open Applications and choose Contact recruiter under the role. You could ask, “Could you share the next steps for this opening?”",action:"Applications"})
     if(!rec&&/\b(match|fit|score|percentage)\b/.test(q)&&/recruiter|response|reviewed|mean|chance/.test(q))return add({question,reply:"That percentage estimates how your profile fits the job. A recruiter can still be waiting to review it. Check the tracker for their actual decision.",action:"Applications"})
     if(rec&&/how (?:can|do) i (?:review|shortlist|contact)/.test(q))return add({question,reply:"Open Jobs, choose Applicants and select the person. Start review records the change. Use Message candidate to follow up privately.",action:"Jobs"})
     if(/^(?:just do what i say|that.s not what i asked|you misunderstood|try again)[.!? ]*$/i.test(question.trim())){
       setMode("Clarification")
       const previous=last?.goal
       return add({question,reply:previous?.keyword?"I searched for “"+previous.keyword+"”"+(previous.location?" in "+previous.location:"")+". Which role, skill or city should I change?":rec?"Which opening should I check?":"Which job title or skill should I search for?"})
     }
     if(!rec&&/\b(github|passport|project evidence)\b/i.test(question)){
       const {projects}=await api("/passport")
       setMode("Skill evidence")
       const info=projects.map(p=>p.repo+" · "+p.evidence.map(e=>e.skill).join(", ")+". "+p.tips[0]).join(" ")
       return add({question,passport:true,reply:info||"Open Passport and paste a public GitHub repository link to scan a project. You decide what to share."})
     }
     setMode("Quick answer")
     const parsed=interpret(question,rec,last?.goal)
     const skillQuestion=!rec&&/what (?:skills|am i missing|should i (?:learn|work on))|missing skills|skill gaps?|skills.*(?:lack|missing|need)|where.*improve/.test(q)
     const fitQuestion=!rec&&/check (?:my )?fit|am i (?:a )?(?:good )?fit|explain my match|why (?:this|that|my) (?:score|match)/.test(q)
     if((skillQuestion||fitQuestion)&&!/roadmap|interview|resume|résumé|how to|become/.test(q)){
       parsed.focus=skillQuestion?"gaps":"why"
       delete parsed.reply
       const named=q.match(/\bfor\s+(?:the\s+)?(.+?)(?:\s+in\s+[^?]+)?[?.!]*$/)?.[1]
       const specific=named&&!/^(this|that|my|the) (job|role|application|position)$/.test(named)
       const previous=messages.findLast(m=>m.question)
       const scoped=last?.checks?.some(c=>c.lines?.length&&c.page!=="Profile")&&["openings","gaps","why"].includes(last.goal.focus)
       const contextId=previous?.roleId||(scoped?last.goal.jobId:null)
       if(!specific&&!/\bin\s+/.test(q)){
         parsed.keyword="";parsed.location=""
         if(contextId)parsed.jobId=contextId
         else if(scoped&&last.goal.focus==="openings"&&!named)Object.assign(parsed,{keyword:last.goal.keyword,location:last.goal.location,remote:last.goal.remote,fresher:last.goal.fresher})
         else if(targetJob)parsed.jobId=targetJob.id
       }else if(specific)parsed.keyword=named.replace(/\s+(role|job|position)$/,"")
     }
     const fast=parsed.focus && (skillQuestion||fitQuestion||parsed.remote||parsed.fresher||/^(clear filters|all locations|any city)[.!?]*$/i.test(question)||/\b(jobs?|roles?|openings?|applications?|applicants?|pipeline|pending|review|daily brief|skill gap)\b/i.test(question)||/^(what about|how about|in |what skills|what should i learn next|explain my match|why that|and )/i.test(question)||locations([]).some(c=>c.toLowerCase()===question.toLowerCase()))
       && !/\b(roadmap|interview|prepare|write|resume|résumé|advice|how do i|how to|tips|become|project|career)\b/i.test(question)
     if(/^(what.s up|whats up|how are you|help|what can you do)[?.! ]*$/i.test(question))
       return add({question,reply:rec?"I'm here. Shall we look at your review queue or find applicants by skill?":"I'm here! Tell me a role and city, or ask about an application."})
     const direct=fast||suggestions[Number(rec)].some(q=>q.toLowerCase()===question.trim().toLowerCase()) ||
       /^(hi+|hey|hello|thanks|thank you|ok+|okay|sure|yes|yep|cool|got it|alright)( pip)?[.! ]*$/i.test(question.trim())
     if(direct)setMode("Quick answer")
     const history=messages.filter(m=>m.question).slice(-3).flatMap(m=>[m.question.slice(0,500),(m.reply||m.checks?.flatMap(c=>c.lines).join(" ")||"").slice(0,700)])
     if(!direct&&!parsed.reply?.startsWith("I can look")&&!/notify me|watch results|watch for|^monitor$/i.test(question)){
       const data=await api("/agents/chat","POST",{question,history}).catch(()=>({mode:"fallback",reason:"Quick answers"}))
       if(data.mode==="quick"){setMode("Quick answer");return add({question,...data})}
       setMode(data.mode==="local"?"Local AI":(data.reason||"Check model")+" · Basic mode")
       if(data.mode==="local"||data.checks?.length)return add({question,...data})
     }
     if(/^(hi+|hey+|hello|hey pip|hii pip|hi pip|hello pip)[!. ]*$/i.test(question.trim()))
       return add({question,reply:rec?"Hey! I’m Pip. Want to see who’s waiting for a first review, or check a particular opening?":"Hey! I’m Pip. What kind of work are you looking for? Try asking me to find Python jobs in Bengaluru."})
     if(/^(thanks?|thank you)/i.test(question.trim()))return add({question,reply:"You’re welcome! I’m here if you want to check anything else."})
   field.current?.focus()
   const goal=parsed
   if(/^(watch results|notify me|monitor)$/i.test(question)&&last&&last.goal.focus!=="brief"){track(last);return add({question,reply:"I’ll check these results every minute while this page is visible."})}
   if(/^(ok+|okay|sure|yes|yep|cool|got it|alright)[.! ]*$/i.test(question.trim())){
       return add({question,reply:last?.goal.focus==="openings"?"Want to dig into that search? Ask “What skills am I missing?” or give me another city.":rec?"Would you like to check pending reviews or see your hiring pipeline?":"What role or city should we explore? You can also ask about your applications."})
     }
     if(goal.reply){
       if(goal.reply.startsWith("I didn’t")&&/\b(?:voice|talking|speaking)\b/i.test(question))return add({question,reply:"Talk to Pip starts hands-free mode. End voice returns to text. What would you like to change?"})
       if(goal.reply.startsWith("I didn’t"))return add({question,...await api("/agents/assist","POST",{question,history}).catch(()=>({reply:"I couldn’t reach the portal. Please retry."}))})
       return add({question,...goal})
     }
     if(!rec&&/near me/i.test(question)){
       goal.location=(await api("/candidates/me")).location||""
       if(!goal.location)return add({question,reply:"Your profile has no city yet. Try “Find jobs in Bengaluru” or add your location in Profile."})
     }
     const {checks,alreadyApplied}=await api("/agents/run","POST",goal)
     if(goal.focus==="openings"&&alreadyApplied&&!checks[0]?.lines.length)
       return add({question,goal,action:"Applications",reply:"You’ve already applied to all the matching openings. Want to check your status or see which skills you could strengthen?"})
     if(["gaps","why"].includes(goal.focus)&&!checks[0]?.lines.length)
       return add({question,goal,action:"Jobs",reply:"I need a role to compare with your profile. Choose an opening or ask me about a specific job title."})
     if(goal.focus!=="queue"&&checks.length===1&&!checks[0].lines.length){
       const hint=[goal.keyword,goal.location,goal.remote&&"remote",goal.fresher&&"zero experience required"].filter(Boolean).join(" · ")
       return add({question,goal,reply:goal.focus==="updates"?"You haven’t submitted any applications yet. Want to explore jobs?":goal.focus==="queue"?"You’re caught up on first reviews.":"I couldn’t find results"+(hint?" for "+hint:"")+". Try a different city or a broader search."})
     }
     add({question,goal,checks,reply:checks.length>1?"Here’s your quick overview.":checks[0]?.count>0&&checks[0]?.page!=="Profile"?({queue:"Here’s where applicants are waiting for you.",openings:"These openings match your search."+[goal.remote&&" Remote only.",goal.fresher&&" No experience required."].filter(Boolean).join(""),people:"Here’s who I found in your applications.",gaps:"Here’s what to focus on next."})[goal.focus]:null})
     if(/notify me|watch for/i.test(question)&&goal.focus!=="brief")track({question,goal,checks})
     return next
   }catch{return add({question,reply:"I couldn’t fetch that. Check your connection and try again."})}
   finally{
     const delay=270-(performance.now()-start)
     if(delay>0)await new Promise(resolve=>setTimeout(resolve,delay))
     if(next)set(old=>[...old,next].slice(-10))
     wait(false);prompt("")
   }
 }
 return createPortal(<div className={"tbchat "+(rec?"mint":"")} onKeyDown={e=>{if(e.key==="Escape")close()}}>
  {open&&<div role="dialog" aria-label={title} className="tbwindow">
   <div className="tbbar"><PipFace/><strong>Pip <span>· {title}</span></strong>
    <button disabled={busy||talk} aria-label="Clear chat" onClick={()=>{track(null);set([])}}><RotateCcw size={17}/></button>
    <button aria-label="Close chat" onClick={close}><X size={20}/></button>
   </div>
   <div className="tbfeed" ref={feed} role="log" aria-live="polite">
    <div className="tbanswer">{rec?"Which opening are you working on? I can find applicants by skill or check your review queue.":targetJob?"Want to go over "+targetJob.title+"? I can explain your fit, suggest a skill to work on or check your application.":"What are you looking for? I can find roles, explain a match or check your applications."}</div>
    {messages.map((m,i)=><div key={i}>
      {m.question&&<div className="tbquestion">{m.question}</div>}
      {m.reply&&<div className="tbanswer">{m.reply}</div>}
      {m.action&&<a className="tbanswer" href={link(m.action)} onClick={close}>Open {m.action} ↗</a>}
      {m.passport&&<a className="tbanswer" onClick={close} href={link("Passport")}>Open Passport ↗</a>}
      {m.sources?.length>0&&<details className="sources"><summary>Retrieved context · {m.sources.length}</summary>{m.sources.map((x,k)=><p key={k}>{x}</p>)}</details>}
      {m.checks?.map(c=><div key={c.tool} className="tbanswer">
       <b>{labels[c.tool]}{c.count>3?" · 3 of "+c.count:""}</b>
       {c.lines.length?c.lines.map((line,k)=><p key={k}>{line}</p>):<p>{c.tool==="queue"?"You’re caught up.":"No results for this check. Try a broader search."}</p>}
       <a href={link(c.page)} onClick={close}>Open {c.page} ↗</a>
      </div>)}
    </div>)}
    {busy&&<><div className="tbquestion">{pending}</div><div className="tbanswer typing" role="status" aria-label="Pip is typing"><i/><i/><i/></div></>}
   </div>
   <div className="tbquick">{suggestions[Number(rec)].map(s=><button key={s} disabled={busy||listening||talk} onClick={()=>send(s)}>{s}</button>)}
    {(watch||last?.goal.focus&&last.goal.focus!=="brief")&&<button onClick={()=>track(watch?null:{...last,checks:(last.checks||[]).slice(-1),reply:null,sources:[]})}>{watch?"Stop monitoring":"Watch results"}</button>}
   </div>
   <Talk send={send} active={talk} change={setTalk} disabled={busy||listening||!!text} notice={notice}/>
   <form onSubmit={e=>{e.preventDefault();send(text)}}>
    <input readOnly={listening||talk} ref={field} value={text} onChange={e=>type(e.target.value)} maxLength={500} aria-label="Ask Pip" placeholder="Message Pip…" />
    <Voice disabled={busy||talk} text={text} type={type} listening={listening} setListening={setListening} notice={notice} focus={field}/>
    <button disabled={!text.trim()||busy||listening} aria-label="Send message"><ArrowUp size={19}/></button>
   </form>
   <small aria-live="polite">{voiceNote||mode||"Read-only assistant"}{watch?" · Watching every minute":""}</small>
  </div>}
  <button ref={launch} className="tblaunch" aria-label={open?"Minimize assistant":title} aria-expanded={open} onClick={()=>open?close():toggle(true)}>
   <PipFace/>{unread?"New activity":"Ask Pip"}
  </button>
 </div>,document.body)
}
