import {useEffect,useRef,useState} from "react"
import {Mic,Square} from "lucide-react"

export default function Voice({disabled,text,type,listening,setListening,notice,focus,limit=500}){
 const active=useRef(null)
 const [supported]=useState(()=>Boolean(window.SpeechRecognition||window.webkitSpeechRecognition))
 useEffect(()=>()=>{const r=active.current;active.current=null;r?.abort();setListening(false)},[setListening])
 function start(){
   if(active.current){active.current.stop();return}
   if(!supported)return notice("Voice unavailable in this browser. Type your message instead.")
   if(!sessionStorage.getItem("tb-voice-ok")){
     if(!confirm("Use English voice typing? Your browser may send audio to its speech service. Review the transcript before sending."))return
     sessionStorage.setItem("tb-voice-ok","yes")
   }
   try{
     const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition
     const r=new Recognition()
     active.current=r
     r.lang="en-IN";r.continuous=false;r.interimResults=false
     let result=false
     r.onresult=e=>{
       if(active.current!==r)return
       const phrase=e.results[0][0].transcript.trim()
       result=true
       type((text.trim()+" "+phrase).trim().slice(0,limit))
       notice("Check the transcript, then send.")
     }
     r.onerror=e=>{
       if(active.current!==r)return
       result=true
       notice(e.error==="not-allowed"?"Allow microphone access or type instead.":e.error==="no-speech"?"No speech detected. Try again.":"Voice unavailable. You can still type.")
     }
     r.onend=()=>{
       if(active.current!==r)return
       active.current=null;setListening(false)
       if(!result)notice("No speech detected. Try again.")
       focus.current?.focus()
     }
     setListening(true);notice("Listening in English… Tap to stop.")
     r.start()
   }catch{active.current=null;setListening(false);notice("Microphone unavailable. Try typing.")}
 }
 const label=listening?"Stop listening":supported?"Dictate a message":"Voice input unavailable"
 return <button disabled={disabled} type="button" title={label} aria-label={label} aria-pressed={listening} className="voice" onClick={start}>{listening?<Square size={15}/>:<Mic size={18}/>}</button>
}
