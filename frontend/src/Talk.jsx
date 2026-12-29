import {useEffect,useRef,useState} from "react"
import {AudioLines} from "lucide-react"

export default function Talk({send,active,change,disabled,notice}){
 const latest=useRef(send),session=useRef(null)
 latest.current=send
 const [status,setStatus]=useState("")
 function stop(message=""){
   const s=session.current
   if(!s)return
   session.current=null
   clearTimeout(s.timer)
   s.rec?.abort()
   if(s.speaking)window.speechSynthesis.cancel()
   change(false);notice(message)
 }
 useEffect(()=>{
   const hide=()=>{if(document.hidden)stop()}
   document.addEventListener("visibilitychange",hide)
   window.addEventListener("pagehide",hide)
   return ()=>{document.removeEventListener("visibilitychange",hide);window.removeEventListener("pagehide",hide);stop()}
 },[])
 function start(){
   const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition
   if(!Recognition||!window.speechSynthesis||!window.SpeechSynthesisUtterance)
     return notice("Voice chat unavailable. Try Chrome or type instead.")
   if(!confirm("Start hands-free chat? Each phrase is sent automatically to Pip. Replies play aloud and the microphone reopens. Your browser may use online speech services. Choose End voice to stop."))return
   const s=session.current={}
   const live=()=>session.current===s
   change(true);notice("")
   function speak(item){
     if(!live())return
     clearTimeout(s.timer)
     const lines=item?.checks?.flatMap(c=>c.lines)||[]
     const answer=[item?.reply,...lines.slice(0,2)].filter(Boolean).join(". ")||"I found no results. Try another search."
     const speech=new SpeechSynthesisUtterance(answer.length>460?answer.slice(0,450).replace(/\s+\S*$/,"")+"… More in chat.":answer)
     speech.lang="en-IN"
     s.speaking=true;setStatus("Speaking")
     speech.onend=()=>{if(live()){s.speaking=false;clearTimeout(s.timer);s.timer=setTimeout(listen,350)}}
     speech.onerror=()=>live()&&stop("Playback failed. Read the reply above.")
     s.timer=setTimeout(()=>live()&&stop("Playback timed out."),70000)
     window.speechSynthesis.speak(speech)
   }
   function listen(){
     if(!live())return
     setStatus("Listening…")
     try{
       const r=s.rec=new Recognition()
       r.lang="en-IN"
       let phrase=""
       r.onresult=e=>{phrase=e.results[0][0].transcript.trim()}
       r.onerror=e=>live()&&stop(e.error==="not-allowed"?"Allow microphone access in site settings.":"Couldn’t hear you. Try voice chat again.")
       r.onend=async()=>{
         if(!live())return
         s.rec=null;clearTimeout(s.timer)
         if(!phrase||/^(stop|end voice|goodbye|stop listening)[.!?]*$/i.test(phrase))return stop("Voice chat ended.")
         if(phrase.length>500)return stop("Try a shorter question.")
         setStatus("Thinking…")
         s.timer=setTimeout(()=>live()&&stop("Still waiting. Check the chat for your reply."),45000)
         const item=await latest.current(phrase)
         if(live()&&item?.endVoice)return stop("Voice chat ended. You can type below.")
         if(live())speak(item)
       }
       s.timer=setTimeout(()=>live()&&stop("Voice chat timed out."),30000)
       r.start()
     }catch{stop("Microphone unavailable. Try typing.")}
   }
   listen()
 }
 return <div className="talkRow"><button type="button" disabled={!active&&disabled} aria-pressed={active} onClick={()=>active?stop():start()}><AudioLines size={16}/>{active?"End voice":"Talk to Pip"}</button><span role="status">{active?status:"Hands-free"}</span></div>
}
