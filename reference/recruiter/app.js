const jb=id=>JOBS.find(j=>j.id==id);
function calc(c,skills){const j=jb(c.j),s=skills||c.sk,
rq=j.req.filter(k=>s.includes(k)),nc=j.nice.filter(k=>s.includes(k));
const score=Math.round(70*rq.length/j.req.length+15*nc.length/j.nice.length+15*Math.min(c.x/j.min,1));
return{score,rq,nc,mr:j.req.filter(k=>!s.includes(k)),mn:j.nice.filter(k=>!s.includes(k))}}
function why(c){const j=jb(c.j),m=calc(c);
let s=`${c.n} covers ${m.rq.length} of ${j.req.length} required skills`+(m.nc.length?` and ${m.nc.length} of ${j.nice.length} preferred (${m.nc.join(', ')})`:' and none of the preferred ones')+'. ';
s+=c.x>=j.min?`${c.x} years of experience meets the ${j.min}-year bar. `:`${c.x} years is ${j.min-c.x} below the ${j.min}-year target. `;
s+=m.mr.length?`Biggest gap: ${m.mr.join(', ')}.`:'No required-skill gaps.';return s}
const tip={TypeScript:'Take a typed React project to production',Testing:'Add unit and integration tests to a portfolio repo','Machine Learning':'Complete an applied ML course with a deployed model',Statistics:'Cover hypothesis testing and regression',Pandas:'Build a data-cleaning project',SQL:'Practise window functions and joins',Python:'Build a small data project in Python',React:'Build and ship a React app','REST APIs':'Integrate a public API','UX Research':'Run and document a usability study','Design Systems':'Build a component library in Figma',Prototyping:'Prototype a flow end to end',Figma:'Complete a Figma design project',CSS:'Rebuild a responsive layout from scratch'};
let S={v:'rank',job:1,st:{},cmp:[]};
const $=q=>document.querySelector(q),tags=(a,c)=>a.map(k=>`<span class="tag ${c}">${k}</span>`).join('');
function toast(t){const e=$('#toast');e.textContent=t;e.classList.add('on');clearTimeout(toast.t);toast.t=setTimeout(()=>e.classList.remove('on'),1800)}
function setSt(id,s){const c=C.find(x=>x.id==id);S.st[id]=S.st[id]==s?null:s;toast(S.st[id]?(s=='sl'?'Shortlisted ':'Rejected ')+c.n:'Cleared '+c.n);render()}
function tog(id){const i=S.cmp.indexOf(id);if(i>=0)S.cmp.splice(i,1);else{if(S.cmp.length>=3)return toast('Compare up to 3 candidates');S.cmp.push(id)}render()}
function card(c,rank){const m=calc(c),st=S.st[c.id];
return`<article class="cand ${st=='rej'?'rej':st=='sl'?'sl':''}"><div><div class="score">${m.score}%</div><div class="bar"><i style="width:${m.score}%"></i></div><div class="mono" style="margin-top:6px">${rank?'Rank '+rank:jb(c.j).t.split(' ').slice(-2).join(' ')}</div></div>
<div><h3>${c.n} <span class="mono">${c.r} · ${c.x} yrs</span></h3><div class="tags">${tags(m.rq.concat(m.nc),'ok')}${tags(m.mr,'no')}</div><p class="why">${why(c)}</p></div>
<div class="act"><button class="b p" onclick="detail(${c.id})">View report</button><button class="b ${st=='sl'?'on':''}" onclick="setSt(${c.id},'sl')">${st=='sl'?'Shortlisted':'Shortlist'}</button><button class="b bad ${st=='rej'?'on':''}" onclick="setSt(${c.id},'rej')">${st=='rej'?'Rejected':'Reject'}</button><button class="b cmp ${S.cmp.includes(c.id)?'on':''}" onclick="tog(${c.id})">${S.cmp.includes(c.id)?'In compare':'Compare'}</button></div></article>`}
function detail(id){const c=C.find(x=>x.id==id),j=jb(c.j),m=calc(c),old=calc(c,c.sk.filter(k=>!c.nw.includes(k))),d=m.score-old.score;
const lvl=m.score>=85?'Ready now':m.score>=65?'Nearly ready':'Developing';
$('#dlg').innerHTML=`<div class="dh"><div><div class="mono">${j.t} · ${j.co}</div><h2 class="serif" style="font-size:34px;margin:2px 0">${c.n}</h2><div class="mono">${c.r} · ${c.x} yrs · ${c.e}</div></div><button class="b" onclick="dlg.close()" aria-label="Close">✕</button></div>
<div class="db"><h4>Skill-gap report <span class="mono">Readiness: ${lvl} · ${m.score}% match</span></h4><div class="box">
<div class="row"><span>Required skills held</span><span>${tags(m.rq,'ok')||'None'}</span></div>
<div class="row"><span>Missing required</span><span>${tags(m.mr,'no')||'None'}</span></div>
<div class="row"><span>Preferred skills held</span><span>${tags(m.nc,'ok')||'None'}</span></div>
<div class="row"><span>Missing preferred</span><span>${tags(m.mn,'no')||'None'}</span></div></div>
<h4>Relevant qualifications</h4><div class="box"><div class="row"><span>Education</span><span>${c.e}</span></div><div class="row"><span>Experience</span><span>${c.x} years (target ${j.min})</span></div></div>
${m.mr.length?`<h4>Suggested ways to close the gap</h4><div class="box">${m.mr.map(k=>`<div class="row"><span>${k}</span><span>${tip[k]||'Complete a hands-on project'}</span></div>`).join('')}</div>`:''}
<h4>Latest resume <span class="mono">Version ${c.v} · updated ${c.up}</span></h4><div class="box"><div class="row"><span>All skills listed</span><span>${tags(c.sk,'')}</span></div>
<div class="row"><span>Recently added</span><span>${c.nw.length?tags(c.nw,'ok'):'<span class="mono">No changes since last version</span>'}</span></div></div>
<h4>Resume-to-opportunity simulation</h4><div class="box"><div class="row"><span>Match before update</span><span>${old.score}%</span></div><div class="row"><span>Match now</span><span><b>${m.score}%</b> <span class="${d?'delta':'mono'}">${d?'+'+d+' pts':'no change'}</span></span></div></div>
<h4>Why this score</h4><p class="why" style="margin:0">${why(c)}</p>
<div class="act" style="flex-direction:row;margin-top:18px"><button class="b" onclick="setSt(${c.id},'sl');dlg.close()">Shortlist</button><button class="b bad" onclick="setSt(${c.id},'rej');dlg.close()">Reject</button></div></div>`;$('#dlg').showModal()}
const dlg=$('#dlg');
function ranked(){return C.filter(c=>c.j==S.job).sort((a,b)=>calc(b).score-calc(a).score)}
function render(){document.querySelectorAll('nav .t').forEach(b=>b.classList.toggle('on',b.dataset.v==S.v));
$('#nc').textContent=S.cmp.length||'';const sl=C.filter(c=>S.st[c.id]=='sl');$('#ns').textContent=sl.length||'';
$('#stats').textContent=`${C.length} candidates · ${JOBS.length} open roles · ${sl.length} shortlisted`;
$('#jobs').innerHTML=JOBS.map(j=>`<button class="job ${j.id==S.job?'on':''}" onclick="S.job=${j.id};S.v='rank';render()"><div class="mono">${j.co} · ${j.loc}</div><h3 class="serif">${j.t}</h3><div class="mono">${C.filter(c=>c.j==j.id).length} applicants · ${j.min}+ yrs</div></button>`).join('');
let h='';const j=jb(S.job);
if(S.v=='rank'){h=`<div class="sec"><h2 class="serif">AI-ranked for ${j.t}.</h2><span class="mono">Best match first</span></div>`+ranked().map((c,i)=>card(c,i+1)).join('')}
else if(S.v=='compare'){const cs=S.cmp.map(i=>C.find(c=>c.id==i));h=`<div class="sec"><h2 class="serif">Side by side.</h2><span class="mono">Pick up to 3 from the ranked list</span></div>`;
if(cs.length<2)h+=`<div class="empty">Select at least two candidates with “Compare” to see them here.</div>`;
else{const sk=[...new Set(cs.flatMap(c=>jb(c.j).req.concat(jb(c.j).nice)))];
h+=`<div class="scroll"><table><tr><th></th>${cs.map(c=>`<th>${c.n}<div class="mono">${jb(c.j).t}</div></th>`).join('')}</tr>
<tr><td>Match</td>${cs.map(c=>`<td class="serif" style="font-size:30px">${calc(c).score}%</td>`).join('')}</tr>
<tr><td>Experience</td>${cs.map(c=>`<td>${c.x} yrs vs ${jb(c.j).min} target</td>`).join('')}</tr>
<tr><td>Education</td>${cs.map(c=>`<td>${c.e}</td>`).join('')}</tr>
${sk.map(k=>`<tr><td>${k}</td>${cs.map(c=>{const jj=jb(c.j),rel=jj.req.includes(k)?'required':jj.nice.includes(k)?'preferred':null;return`<td>${!rel?'<span class="mono">n/a</span>':c.sk.includes(k)?`<span class="tag ok">Has</span> <span class="mono">${rel}</span>`:`<span class="tag no">Missing</span> <span class="mono">${rel}</span>`}</td>`}).join('')}</tr>`).join('')}
<tr><td>Why</td>${cs.map(c=>`<td>${why(c)}</td>`).join('')}</tr>
<tr><td>Decision</td>${cs.map(c=>`<td><button class="b ${S.st[c.id]=='sl'?'on':''}" onclick="setSt(${c.id},'sl')">Shortlist</button> <button class="b bad ${S.st[c.id]=='rej'?'on':''}" onclick="setSt(${c.id},'rej')">Reject</button></td>`).join('')}</tr></table></div>`}}
else{const sl=C.filter(c=>S.st[c.id]=='sl'),rj=C.filter(c=>S.st[c.id]=='rej');h=`<div class="sec"><h2 class="serif">Your shortlist.</h2><span class="mono">${rj.length} rejected</span></div>`+(sl.length?sl.sort((a,b)=>calc(b).score-calc(a).score).map(c=>card(c)).join(''):`<div class="empty">Nobody shortlisted yet. Open the ranked list and shortlist your strongest matches.</div>`)}
$('#main').innerHTML=h}
document.querySelectorAll('nav .t').forEach(b=>b.onclick=()=>{S.v=b.dataset.v;render()});
$('#post').onclick=()=>toast('Role posting is not part of this demo');
render();

