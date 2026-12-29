import "./mode.css"
const page=document.documentElement
function setTheme(value){
 page.dataset.theme=value
 for(const b of document.querySelectorAll('tb-theme button')){
   b.textContent=value==='dark'?'☀':'☾'
   b.title=value==='dark'?'Switch to light mode':'Switch to dark mode'
   b.setAttribute('aria-label',b.title)
 }
}
class Theme extends HTMLElement{
 connectedCallback(){
   const button=document.createElement('button')
   button.type='button'
   this.replaceChildren(button)
   button.onclick=()=>{
     const mode=page.dataset.theme==='dark'?'light':'dark'
     setTheme(mode)
     localStorage.setItem('tb-theme',mode)
   }
   setTheme(localStorage.getItem('tb-theme')||'light')
 }
}
setTheme(localStorage.getItem('tb-theme')||'light')
if(!customElements.get('tb-theme'))customElements.define('tb-theme',Theme)
