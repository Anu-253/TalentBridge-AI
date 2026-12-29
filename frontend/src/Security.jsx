import {useState,useRef} from "react"
import api from "./services/api"
export default function Security({logout}){
 const dialog=useRef()
 const [state,set]=useState({}),[error,fail]=useState(""),[busy,wait]=useState(false)
 async function open(){
   set({});fail("");dialog.current.showModal()
   try{set(await api("/auth/mfa"))}catch(e){fail(e.message)}
 }
 async function submit(e){
   e.preventDefault()
   const form=e.currentTarget
   if(busy)return
   wait(true);fail("")
   try{
     const result=await api("/auth/mfa","POST",Object.fromEntries(new FormData(form)))
     set(result)
   }catch(e){fail(e.message)}
   finally{wait(false)}
 }
 return <><button onClick={open}>Security</button>
 <dialog ref={dialog} className="securityPanel" aria-label="Account security" onCancel={e=>{if(busy||state.backup)e.preventDefault()}} onClose={()=>set({})}>
 <h2>Two-step sign-in</h2>
 {state.enabled===true?<p>Authenticator protection is on. Using your recovery code at sign-in disables it so you can pair another device.</p>:state.backup?<><p>Enabled. Save this single-use recovery code privately before signing in again. It replaces the app code once and turns off MFA.</p><code>{state.backup}</code><button className="primary" onClick={logout}>Saved it · Sign in again</button></>:state.secret||state.enabled===false?
 <form onSubmit={submit}>
 <p>Use an authenticator app to add a time-based code to your sign-in.</p>
 <label>Current password<input required type="password" autoComplete="current-password" name="password"/></label>
 {state.secret&&<><p>In your authenticator, choose manual setup, name it TalentBridge and enter this private key. Finish within 10 minutes.</p><code>{state.secret}</code>
 <label>Six-digit code<input name="code" required pattern="[0-9]{6}" inputMode="numeric" autoComplete="one-time-code"/></label></>}
 <button disabled={busy} className="primary">{state.secret?"Verify and enable":"Get setup key"}</button></form>:null}
 <div role="alert">{error}</div>
 {!state.backup&&<button disabled={busy} onClick={()=>dialog.current.close()}>Close</button>}
 </dialog></>
}
