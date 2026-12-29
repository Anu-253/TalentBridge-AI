import {Fit} from "./Fit"
import {Inbox,Timeline,contact} from "./Inbox"
import Security from "./Security"
import {cityName,locations} from "./locations"
import "./mode";
import Assistant from "./Assistant";
import {Review,stages as labels} from "./Review";
import { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import api from "./services/api";
import "./dashboard.css";
const unique = (values) => [...new Set(values.filter(Boolean))].sort();
const level = (j) =>
  j.experienceMin === 0
    ? "Freshers"
    : j.experienceMin < 3
      ? "Early career"
      : j.experienceMin < 5
        ? "Mid-level"
        : "Senior";
function select(label, values, value, set) {
  return (
    <label>
      {label}
      <select value={value} onChange={(e) => set(e.target.value)}>
        <option value="">{label==="Job location"?"All locations":label==="Experience"?"All levels":"All"}</option>
        {values.map((v) => (
          <option key={v}>{v}</option>
        ))}
      </select>
    </label>
  );
}
function tags(items) {
  return (
    <div className="tags">
      {items.map((x) => (
        <span key={x}>{x}</span>
      ))}
    </div>
  );
}
function logout() {
    Object.keys(sessionStorage).filter(k=>k.startsWith("tb-chat-")).forEach(k=>sessionStorage.removeItem(k));
  sessionStorage.removeItem("tb");
  location.replace("./index.html");
}
function Wave() {
  return (
    <svg
      className="art"
      viewBox="0 0 1200 275"
      preserveAspectRatio="none"
      aria-hidden="true"
      fill="none"
      stroke="#484941"
      strokeWidth=".75"
    >
      {Array.from({ length: 43 }, (_, j) => (
        <path
          key={j}
          d={`M-10 ${40 + j * 5.5} C200 ${-105 + j * 11} 270 ${355 - j * 2} 600 ${285 + j * 2} S984 ${-115 + j * 10} 1210 ${57 + j * 4.5}`}
        />
      ))}
    </svg>
  );
}
async function loadJobs() {
  const first = await api("/jobs?pageSize=100&sortBy=match");
  for (let p = 2; p <= Math.ceil(first.total / 100); p++)
    first.items.push(
      ...(await api("/jobs?pageSize=100&sortBy=match&page=" + p)).items,
    );
  return [...new Map(first.items.map((j) => [j.id, j])).values()];
}
function Dashboard() {
  const [saving,savingNow]=useState(false)
  const [saveNote,note]=useState(null)
  async function saveYears(e){
    e.preventDefault()
    if(busy||saving)return
    const years=e.currentTarget.elements.namedItem("years").valueAsNumber
    savingNow(true);lock(true);note(null)
    try{
      await api("/candidates/me","PUT",{experienceYears:years})
      const saved=await api("/candidates/me")
      if(saved.experienceYears!==years)throw new Error("Couldn’t confirm the saved value. Refresh and try again.")
      set(old=>({...old,profile:saved}))
      note({text:"Saved to your profile · "+years+(years===1?" year":" years")+". Previous applications keep their original details."})
      refresh()
    }catch(e){note({error:true,text:e.message})}
    finally{savingNow(false);lock(false)}
  }
  const [apply,setApply]=useState(null);
  const [data, set] = useState(null),
    [rev, reload] = useState(0),
    [target, pick] = useState(""),
    [city, loc] = useState(""),
    [stage, filter] = useState(""),
    [place, where] = useState(""),
    [experience, limit] = useState(""),
    [saved, saveOnly] = useState(false),
    [modal, show] = useState(null),
    [error, err] = useState(""),
    [busy, lock] = useState(false),
    [entries, list] = useState(null);
  const dialog = useRef();
  useEffect(() => {
    let active = true;
    async function init() {
      if (!sessionStorage.tb) return logout();
      const user = await api("/auth/me"),
        rec = user.role === "recruiter";
      const [health, jobs, profile, apps] = await Promise.all([
        api("/health"),
        rec ? api("/recruiters/me/jobs").then((v) => v.items) : loadJobs(),
        api("/" + user.role + "s/me"),
        rec ? null : api("/applications/me"),
      ]);
      if (active) set({ user, rec, health, jobs, profile, apps: apps?.items });
    }
    init().catch((e) => {
      if (active) err(e.message);
    });
    return () => {
      active = false;
    };
  }, [rev]);
  const { user, rec, jobs = [], profile, apps = [] } = data || {};
  const eligible = jobs.filter(
    (j) =>
      (!experience || level(j) === experience) &&
      (!city || cityName(j.location) === city) &&
      (!saved || j.saved),
  );
  const job = eligible.find((j) => j.id === target) || (!rec && eligible.find(j=>!j.applied)) || eligible[0];
  useEffect(() => {
    let active = true;
    if (rec && job)
      api("/jobs/" + job.id + "/applicants")
        .then((v) => {
          if (active) list(v);
        })
        .catch((e) => {
          if (active) err(e.message);
        });
    return () => {
      active = false;
    };
  }, [rec, job?.id, rev]);
  useEffect(() => {
    if (modal) dialog.current.showModal();
  }, [modal]);
  function refresh() {
    err("");
    list(null);
    reload((v) => v + 1);
  }
  async function act(url, method, body) {
    if (busy) return;
    lock(true);
    err("");
    try {
      await api(url, method, body);
      show(null);
      refresh();
    } catch (e) {
      err(e.message);
    } finally {
      lock(false);
    }
  }
  if (!data)
    return (
      <main>
        <p>{error || "Opening your workspace…"}</p>
        <button className="secondary" onClick={refresh}>
          Retry
        </button>{" "}
        <button onClick={logout}>Sign out</button>
      </main>
    );
  const link = (p) => "./workspace.html#/" + user.role + "/" + p.toLowerCase();
  const people = job && entries?.jobId === job.id ? entries.items : [];
  const matches = people.filter(
    (a) =>
      (!place || cityName(a.candidate.location) === place) &&
      (!stage || labels[a.status] === stage),
  );
  const pipeline = rec ? people : apps;
  const currentApplication = !rec && job?.applied && apps.find(a => (a.jobId || a.job?.id) === job.id);
  const reviewed = people.filter((a) => a.status !== "applied").length;
  const score = rec
    ? people.length
      ? (100 * reviewed) / people.length
      : 0
    : job?.match?.score || 0;
  const first = matches.find((a) => a.status === "applied");
  const selected = modal?.job,
    person = modal?.person;
  function choose(id) {
    pick(id);
    filter("");
    where("");
    show(null);
  }
  function review(a) {
    show({ person: a });
  }
  function application(a) {
    return (
      <div className="item" key={a.applicationId}>
        <button className="main" onClick={() => review(a)}>
          <h3>{a.candidate.fullName}</h3>
          <small>
            {a.candidate.skills.length?a.match.score+"% match":"Match unavailable"} · {a.candidate.experienceYears} yrs ·{" "}
            {a.candidate.location || "Location unavailable"}
          </small>
          {modal?.compare && a.match && (
            <p>
              Matched · {a.match.matched.join(", ") || "None"}
              <br />
              Missing · {a.match.missing.join(", ") || "None"}
            </p>
          )}
        </button>
        <span className="pill">{labels[a.status]}</span>
        <button
          className="icon"
          aria-label={"Review " + a.candidate.fullName}
          onClick={() => review(a)}
        >
          ↗
        </button>
      </div>
    );
  }
  const cityPicker = select(
    "Job location",
    locations(jobs.map((j) => j.location)),
    city,
    (v) => {
      loc(v);
      choose("");
    },
  );
  return (
    <>
      {apply&&<Review job={apply} onClose={()=>setApply(null)} onSent={()=>{setApply(null);refresh()}}/>}
      <header>
        <a className="logo" href="./dashboard.html" title="Dashboard">
          <svg viewBox="0 0 40 22">
            <path d="M0 10L19 1V12L0 21ZM21 1L40 10V21L21 12Z" />
          </svg>
          <span>
            TalentBridge<sup> AI</sup>
          </span>
        </a>
        <tb-theme></tb-theme><Inbox rec={rec}/><div className="inline">
          <a className="text" href={link("Profile")}>
            Profile
          </a>
          <button className="primary" onClick={logout}>
            Sign out
          </button>
        </div>
      </header>
      <div className="links">
        <Security logout={logout}/>
        {(rec
          ? ["Jobs", "Profile"]
          : [
              "Jobs",
              "Saved",
              "Applications",
              "Readiness",
              "Simulator",
              "Passport",
              "Profile",
            ]
        ).map((p) => (
          <a key={p} href={link(p)}>
            {p === "Profile" && !rec ? "Profile & résumé" : p}
          </a>
        ))}
        <button onClick={refresh}>↻ Refresh</button>
      </div>
      <main>
        {error && (
          <p className="message" role="alert">
            {error}
          </p>
        )}
        {data.health.environment==="demo"&&<div style={{fontSize:12,color:"#245c56",marginBottom:12}}>Demo mode · Data resets when the server stops</div>}
        <Assistant targetJob={job} uid={user.id||user.email} rec={rec} link={link}/>
        <div className="line intro">
          <div>
            <h1>
              {rec ? (
                <>
                  Hiring <i>overview.</i>
                </>
              ) : (
                <>
                  Welcome back, <i>{user.fullName.split(" ")[0]}.</i>
                </>
              )}
            </h1>
            <p>
              {rec
                ? user.companyName + " · " + user.fullName
                : "Explore your matches and plan your next move."}
            </p>
          </div>
          {rec ? (
            <div className="inline">
              <div className="pick">
                {select(
                  "Experience",
                  ["Freshers","Early career","Mid-level","Senior"],
                  experience,
                  (v) => {
                    limit(v);
                    choose("");
                  },
                )}
                {cityPicker}
                {(city||experience)&&<button className="secondary" onClick={()=>{loc("");limit("");choose("")}}>Clear filters</button>}
                <label>
                  Opening
                  <select
                    disabled={!eligible.length} value={job?.id || ""}
                    onChange={(e) => choose(e.target.value)}
                  >
                    {!eligible.length&&<option value="">{jobs.length?"No matches":"No openings yet"}</option>}
                    {eligible.map((j) => (
                      <option key={j.id} value={j.id}>
                        {j.title} · {j.location} ({j.status})
                      </option>
                    ))}
                  </select>
                </label>
                <a className="primary" href={link("Jobs")}>
                  Manage jobs ↗
                </a>
              </div>
            </div>
          ) : (
            <div className="inline">
              <button className="secondary" onClick={() => saveOnly(!saved)}>
                {saved ? "All jobs" : "Saved jobs"}
              </button>
              <a className="primary" href={link("Applications")}>
                Track applications ↗
              </a>
            </div>
          )}
        </div>
        <div className="tbmetrics">{(rec?[["Open roles",jobs.filter(j=>j.status==="open").length],["Applications",jobs.reduce((n,j)=>n+(j.applicantCount||0),0)],["All postings",jobs.length]]:[["Open roles",jobs.length],["Saved roles",jobs.filter(j=>j.saved).length],["Applications",apps.length]]).map(([label,n])=><div key={label}><Ticker n={n}/>{label}</div>)}</div>
        <div className="grid">
          <section
            className={rec ? "panel hero" : "panel hero focusRole"}
            onPointerMove={(e) => {
              const b = e.currentTarget.getBoundingClientRect();
              e.currentTarget.style.setProperty(
                "--ay",
                ((e.clientX - b.left) / b.width - 0.5) * 8 + "deg",
              );
            }}
            onPointerLeave={(e) => e.currentTarget.style.removeProperty("--ay")}
          >
            <Wave />
            <div>
              <span className="over">
                {rec ? "Your opening" : job?.applied?(labels[currentApplication?.status] || "Application sent"):"Suggested role"}
              </span>
              <h2>{job?.title || (rec&&!jobs.length?"Post your first opening":"No matching jobs")}</h2>
              {job ? (
                <>
                  <p>
                    {job.location} · {job.workMode} · {job.experience}
                  </p>
                  <p>{rec ? job.status : job.company}</p>
                  {!rec && job.requiredSkills?.length > 0 && (
                    <div className="roleSkills" aria-label="Required skills">
                      {job.requiredSkills.slice(0,4).map(skill => <span key={skill}>{skill}</span>)}
                      {job.requiredSkills.length > 4 && <span>+{job.requiredSkills.length - 4}</span>}
                    </div>
                  )}
                </>
              ) : (
                <p>
                  {jobs.length
                    ? "Try clearing your filters."
                    : rec
                      ? "Create your first job."
                      : "Check again when a recruiter posts a job."}
                </p>
              )}
              {job && !rec ? <div className="fitActions">
                {job.applied?<a className="primary" href={link("Applications")}>Track application</a>:<button className="primary" onClick={()=>setApply(job)}>Apply</button>}
                <button className="secondary" onClick={()=>show({job})}>Check fit</button>
              </div> : !job ? (
                <a className="primary block" href={link("Jobs")}>
                  {rec?"Manage openings ↗":"Jobs ↗"}
                </a>
              ) : (
                <button
                  className="primary"
                  onClick={() =>
                    rec
                      ? first
                        ? review(first)
                        : show({ all: true })
                      : show({ job })
                  }
                >
                  {rec
                    ? first
                      ? "Review"
                      : "View applicants"
                    : "View skill report"}{" "}
                  →
                </button>
              )}
            </div>
            {job && rec && (
              <div className="orb">
                <svg viewBox="0 0 100 100">
                  <circle cx="50" cy="50" r="43" stroke="white" />
                  <circle
                    cx="50"
                    cy="50"
                    r="43"
                    stroke="var(--accent)"
                    pathLength="100"
                    strokeDasharray={score + " 100"}
                    strokeLinecap="round"
                  />
                </svg>
                <div>
                  <strong>
                    {rec ? reviewed + "/" + people.length : score + "%"}
                  </strong>
                  <small>{rec ? "Reviewed" : "Job match"}</small>
                </div>
              </div>
            )}
          </section>
          <section className="panel stageSummary">
            <div className="line">
              <h2>{rec ? "Hiring pipeline" : "Applications"}</h2>
              <button className="text" onClick={() => show({ all: true })}>
                View all ↗
              </button>
            </div>
            {Object.entries(labels).map(([s, label]) => {
              let n = pipeline.filter((a) => a.status === s).length;
              return (
                <div className="stat" key={s}>
                  <div className="line">
                    <p>{label}</p>
                    <strong>{n}</strong>
                  </div>
                  <div className="track">
                    <b
                      style={{
                        width: (100 * n) / (pipeline.length || 1) + "%",
                      }}
                    />
                  </div>
                </div>
              );
            })}
          </section>
          <section className="panel list">
            <div className="line">
              <h2>
                {rec ? "Applicants" : saved ? "Saved jobs" : "Jobs for you"}
              </h2>
              {rec ? (
                <button
                  className="text"
                  onClick={() => show({ compare: true })}
                >
                  Compare ↗
                </button>
              ) : (
                <a href={link("Jobs")}>Search jobs ↗</a>
              )}
            </div>
            {rec ? (
              <>
                <div className="pick search">
                  {select(
                    "Applicant location",
                    unique(people.map((a) => cityName(a.candidate.location))),
                    place,
                    where,
                  )}
                  {select("Status", Object.values(labels), stage, filter)}
                </div>
                {matches.map(application)}
                {!matches.length && (
                  <p>
                    {job && entries?.jobId !== job.id && !error
                      ? "Loading applicants…"
                      : "No matching applicants."}
                  </p>
                )}
              </>
            ) : (
              <>
                <form
                  className="pick search"
                  key={profile.experienceYears}
                  onSubmit={saveYears}
                >
                  {cityPicker}
                  <label>
                    Experience in years
                    <input
                      name="years" disabled={saving} onChange={()=>note(null)}
                      required
                      type="number"
                      step="any"
                      min="0"
                      max="60"
                      defaultValue={profile.experienceYears}
                    />
                  </label>
                  <button className="secondary" disabled={busy}>
                    {saving?"Saving…":"Save experience"}
                  </button>
                </form>
                {saveNote&&<p className="expNote" role={saveNote.error?"alert":"status"}>{saveNote.text}</p>}
                {eligible.map((j) => (
                  <div className="item" key={j.id}>
                    <button className="main" onClick={() => show({ job: j })}>
                      <h3>{j.title}</h3>
                      <small>
                        {j.company} · {j.location} · {j.experience}
                      </small>
                      <small>
                        {profile.experienceYears < j.experienceMin
                          ? "Below minimum"
                          : j.experienceMax != null &&
                              profile.experienceYears > j.experienceMax
                            ? "Above range"
                            : "Meets minimum"}
                        
                      </small>
                    </button>
                    {j.applied?<span className="pill">Applied</span>:<button className="pill" onClick={()=>setApply(j)}>Apply</button>}
                    <button
                      disabled={busy}
                      onClick={() =>
                        act("/saved-jobs/" + j.id, j.saved ? "DELETE" : "POST")
                      }
                    >
                      {j.saved ? "Unsave" : "Save"}
                    </button>
                  </div>
                ))}
                {!eligible.length && <p>No matching jobs.</p>}
              </>
            )}
          </section>
          <section className="panel last">
            <h2>{rec ? "Role requirements" : "Skill gap"}</h2>
            {job && !rec && !job.match ? <p>Add skills to see your gaps.</p> : job && (
              <>
                <p className="pad">
                  {rec ? job.description : "Matched skills"}
                </p>
                {tags(rec ? job.requiredSkills : job.match.matched)}
                {!rec && (
                  <>
                    <h3>Skills to develop</h3>
                    {tags(job.match.missing)}
                    {!job.match.missing.length && (
                      <p>All required skills matched.</p>
                    )}
                  </>
                )}
              </>
            )}
            <a className="block text" href={link(rec ? "Jobs" : "Readiness")}>
              {rec ? "Manage openings" : "Readiness report"} ↗
            </a>
          </section>
        </div>
        <footer>
          {data.health.environment === "demo"
            ? "Temporary demo"
            : "Connected workspace"}{" "}
          · Provisional scoring · Review evidence before making decisions
        </footer>
      </main>
      {modal && (
        <dialog ref={dialog} onCancel={() => show(null)}>
          <div className="line">
            <h2>
              {selected?.title ||
                person?.candidate.fullName ||
                (rec
                  ? modal.compare
                    ? "Compare applicants"
                    : "Applicants"
                  : "Applications")}
            </h2>
            <button className="icon" onClick={() => show(null)}>
              ✕
            </button>
          </div>
          {error && <p role="alert">{error}</p>}
          {selected ? (
            <>
              <p>
                {selected.company} · {selected.location}
              </p>
              <p>{selected.description}</p>
              <Fit job={selected} years={profile.experienceYears}/>
              <button
                className="secondary block"
                onClick={() => choose(selected.id)}
              >
                Set as target role
              </button>
              <button
                disabled={busy || selected.applied}
                className="primary block"
                onClick={()=>{show(null);setApply(selected)}}
              >
                {selected.applied
                  ? "Applied"
                  : "Apply"}
              </button>
              <a className="block text" href={link("Profile")}>
                Update résumé
              </a>
            </>
          ) : person ? (
            <>
              <p>
                {person.candidate.email} · {person.candidate.location} ·{" "}
                {person.candidate.experienceYears} yrs
              </p>
              <button onClick={()=>{show(null);contact(person.applicationId)}}>Message candidate</button>{person.coverNote&&<p>Cover note · {person.coverNote}</p>}{person.candidate.skills.length?<><p>{person.match.explanation}</p>
              <h3>Matched skills</h3>
              {tags(person.match.matched)}
              <p>Missing · {person.match.missing.join(", ") || "None"}</p></>:<p>No skills submitted · Match unavailable</p>}
              {Object.keys(labels)
                .filter((s) => person.status !== s)
                .map((s) => (
                  <button
                    key={s}
                    className="secondary block"
                    disabled={busy}
                    onClick={() =>
                      act(
                        "/applications/" + person.applicationId + "/status",
                        "PATCH",
                        { status: s },
                      )
                    }
                  >
                    {s === "applied"
                      ? "Reset to submitted"
                      : s === "reviewing" ? "Start review" : s === "shortlisted"
                        ? "Shortlist"
                        : s==="rejected"?"Reject":({interview:"Move to interview",offered:"Mark offer extended",hired:"Mark hired"})[s]}
                  </button>
                ))}
            </>
          ) : rec ? (
            (modal.compare ? matches : people).length ? (
              (modal.compare ? matches : people).map(application)
            ) : (
              "No applicants."
            )
          ) : apps.length ? (
            apps.map((a) => (
              <div className="item" key={a.id}>
                {a.job?.title || "Job unavailable"}
                <span className="pill">{labels[a.status]}</span>
              </div>
            ))
          ) : (
            "No applications yet."
          )}
        </dialog>
      )}
    </>
  );
}
createRoot(document.getElementById("root")).render(<Dashboard />);

function Ticker({n}){
 const [value,set]=useState(0)
 const current=useRef(0)
 useEffect(()=>{
   const from=current.current,start=performance.now()
   let frame
   function step(now){
     const t=matchMedia("(prefers-reduced-motion: reduce)").matches?1:Math.min(1,Math.max(0,(now-start)/600))
     current.current=Math.round(from+(n-from)*(1-(1-t)**3))
     set(current.current)
     if(t<1)frame=requestAnimationFrame(step)
   }
   frame=requestAnimationFrame(step)
   return ()=>cancelAnimationFrame(frame)
 },[n])
 return <strong>{value}</strong>
}
