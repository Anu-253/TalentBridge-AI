import {Fit,ApplicationFit} from "./Fit"
import {Inbox,Timeline,contact} from "./Inbox"
import {cities,locations} from "./locations"
import Passport,{SharedEvidence} from "./Passport"
import "./mode";
import Assistant from "./Assistant";
import {Review,Extraction,Skills,stages} from "./Review";
import {
  HashRouter,
  Routes,
  Route,
  Navigate,
  useNavigate,
  useParams,
} from "react-router-dom";
import { useState, useEffect } from "react";
import Welcome from "./pages/Welcome";
import Candidate from "./pages/CandidateLogin";
import Recruiter from "./pages/RecruiterLogin";
import Logo from "./Logo";
import request from "./services/api";
import "./portal.css";

function Redirect({to}){
 useEffect(()=>{window.location.replace(to)},[to])
 return null
}
export default function App() {
  return (
    <HashRouter>
      <Routes>
        <Route path="/" element={<Redirect to="./index.html" />} />
        <Route path="/candidate/login" element={<Redirect to="./index.html#candidate-login" />} />
        <Route path="/recruiter/login" element={<Redirect to="./index.html#recruiter-login" />} />
        <Route path="/:role/:page" element={<Screen />} />
        <Route path="*" element={<Navigate to="/" />} />
      </Routes>
    </HashRouter>
  );
}
const split = (s) =>
  s
    .split(",")
    .map((x) => x.trim())
    .filter(Boolean);
const list = (a) => a?.join(", ") || "None";
const date = (s) => new Date(s).toLocaleDateString();
function Field({
  name,
  label,
  value,
  type = "text",
  required = false,
  options,
  ...props
}) {
  const attrs = { name, required, defaultValue: value ?? "", ...props };
  return (
    <label>
      {label}
      {options ? (
        <select {...attrs}>
          {options.map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
      ) : type === "area" ? (
        <textarea rows="4" {...attrs} />
      ) : (
        <input list={name==="location"?"city-list":undefined} type={type} {...attrs} />
      )}
    </label>
  );
}
function Match({ m }) {
  if (!m) return <p>Add skills or upload a résumé to see your match.</p>;
  return <section className="assessment">
   <strong>{m.score}% match</strong>
   <h4>Matched skills</h4><Skills items={m.matched}/>
   <h4>Required skills to develop</h4><Skills items={m.missing}/>
   {m.missingPreferred?.length>0&&<p>Preferred · {list(m.missingPreferred)}</p>}
   <details><summary>How this was calculated</summary><p>{m.explanation}</p></details>
  </section>
}
function Screen() {
  const { role, page } = useParams();
  if(page==='dashboard')return <Redirect to='./dashboard.html' />;return <Portal key={role + page} />;
}
function Portal() {
  const [apply,setApply]=useState(null);
  const { role, page } = useParams(),
    nav = useNavigate(),
    rec = role === "recruiter";
  const pages = rec
    ? ["Dashboard", "Jobs", "Profile"]
    : [
        "Dashboard",
        "Jobs",
        "Saved",
        "Applications",
        "Readiness",
        "Simulator",
        "Passport",
        "Profile",
      ];
  const [data, set] = useState(null),
    [error, err] = useState(""),
    [notice, say] = useState(""),
    [rev, reload] = useState(0),
    [busy, lock] = useState(false);
  const [query, search] = useState(""),
    [num, turn] = useState(1),
    [selected, pick] = useState(""),
    [ids, choose] = useState([]),
    [report, show] = useState([]),
    [edit, form] = useState(null),
    [sim, result] = useState(null),
    [target, focus] = useState("");
  const go = (p) => nav("/" + role + "/" + p.toLowerCase());
  const refresh = () => reload((v) => v + 1);
  useEffect(() => {
    say("");
    pick("");
    choose([]);
    show([]);
    form(null);
    result(null);
    turn(1);
    search("");
    focus("");
  }, [role, page]);
  useEffect(() => {
    let alive = true;
    async function load() {
      set(null);
      err("");
      if (!sessionStorage.tb)
        return nav("/" + role + "/login", { replace: true });
      const user = await request("/auth/me");
      if (!alive) return;
      if (user.role !== role || !pages.some((p) => p.toLowerCase() === page))
        return nav("/" + user.role + "/dashboard", { replace: true });
      const paths = { health: "/health", ai: "/ai/status" };
      if (page === "dashboard" || (rec && page === "jobs"))
        paths.d = "/" + role + "s/me/dashboard";
      if (page === "profile") paths.profile = "/" + role + "s/me";
      if (!rec && ["profile", "jobs", "saved"].includes(page))
        paths.files = "/resumes";
      if (!rec && page === "jobs") {
        paths.jobs = "/jobs?page=" + num + "&pageSize=10&" + query;
        paths.filters = "/jobs/filters";
      }
      if (page === "saved") paths.jobs = "/saved-jobs";
      if (page === "applications") paths.apps = "/applications/me";
      if (["readiness", "simulator"].includes(page))
        paths.roles = "/simulator/roles";
      if (page === "readiness")
        paths.ready =
          "/candidates/me/readiness" + (target ? "?targetJobId=" + target : "");
      if (rec && page === "jobs" && selected)
        paths.people = "/jobs/" + selected + "/applicants";
      const values = await Promise.all(
        Object.values(paths).map((x) => request(x)),
      );
      if (alive)
        set({
          user,
          ...Object.fromEntries(
            Object.keys(paths).map((k, i) => [k, values[i]]),
          ),
        });
    }
    load().catch((e) => {
      if (alive) err(e.message);
    });
    return () => {
      alive = false;
    };
  }, [role, page, rev, query, num, selected, target]);
  useEffect(()=>{if(data && notice.startsWith("Resume added")) document.querySelector(".extraction")?.scrollIntoView({block:"start"})},[data,notice]);
  async function act(fn, msg) {
    if (busy) return;
    lock(true);
    err("");
    say("");
    try {
      await fn();
      if (msg) {
        say(msg);
        refresh();
      }
    } catch (e) {
      err(e.message);
      window.scrollTo(0, 0);
    } finally {
      lock(false);
    }
  }
  const submit = (fn, msg) => (e) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    act(() => fn(Object.fromEntries(fd), fd), msg);
  };
  const {
    user,
    d,
    profile: p,
    files,
    jobs,
    apps,
    roles,
    ready,
    people,
    filters,
  } = data || {};
  const jobList = d?.jobs || [];
  const stats = !d
    ? {}
    : rec
      ? {
          "Open roles": d.stats.openRoles,
          Applicants: d.stats.totalApplicants,
          "Awaiting review": d.stats.pending,
          Shortlisted: d.stats.shortlisted,
        }
      : {
          Readiness: d.openJobs ? d.readiness.score + "%" : "—",
          "Matched jobs": d.jobMatches,
          Applications: d.applications.total,
          Saved: d.savedJobs,
        };
  const roleOptions = roles?.map((j) => (
    <option key={j.jobId} value={j.jobId}>
      {j.title} · {j.company}
    </option>
  ));
  const download = (id) =>
    act(async () => {
      const b = await request(
        "/resumes/" + id + "/file",
        "GET",
        undefined,
        "blob",
      );
      const a = document.createElement("a");
      a.href = URL.createObjectURL(b);
      a.download = "resume." + (b.type === "application/pdf" ? "pdf" : "docx");
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    });
  return (
    <div className={"portal "+(rec?"hiring":"seeking")}>
      {user?.role===role&&<Assistant rec={rec} uid={user.id||user.email} link={p=>"#/"+role+"/"+p.toLowerCase()}/>}
      {apply&&<Review job={apply} onClose={()=>setApply(null)} onSent={()=>{setApply(null);say("Application submitted");refresh();window.scrollTo(0,0)}}/>}
      <header>
        <a className="brandHome" href="./dashboard.html" title="Back to dashboard"><b>
          <Logo /> TalentBridge<sup>AI</sup>
        </b></a>
        <tb-theme></tb-theme><Inbox rec={rec}/><div>
          {role} · {user?.fullName}
        </div>
        <button
          onClick={() => {
    Object.keys(sessionStorage).filter(k=>k.startsWith("tb-chat-")).forEach(k=>sessionStorage.removeItem(k));
            sessionStorage.removeItem("tb");
            nav("/");
          }}
        >
          Sign out
        </button>
      </header>
      <nav>
        {pages.map((x) => (
          <button
            className={page === x.toLowerCase() ? "solid" : ""}
            key={x}
            onClick={() => go(x)}
          >
            {x}
          </button>
        ))}
      </nav>
      <main><datalist id="city-list">{cities.map(c=><option key={c} value={c}/>)}</datalist>
        <div className="row">
          <small>{rec?"Recruiter":"Candidate"} workspace</small>
          <button onClick={refresh}>↻ Refresh</button>
        </div>
        {error && <p role="alert">{error}</p>}
        {notice && <p role="status">{notice}</p>}
        {!data && !error && <p>Loading…</p>}
        {data && (
          <>
            <h1>
              {page === "dashboard" ? (
                <>
                  Hello, <em>{user.fullName.split(" ")[0]}.</em>
                </>
              ) : page === "jobs" && rec ? (
                "Your openings"
              ) : (
                page[0].toUpperCase() + page.slice(1)
              )}
            </h1>
            {page==="passport"&&!rec&&<Passport key={rev}/>}
            {page === "dashboard" && (
              <>
                <div className="stats">
                  {Object.entries(stats).map(([k, v]) => (
                    <article key={k}>
                      {k}
                      <h2>{v}</h2>
                    </article>
                  ))}
                </div>
                <article>
                  <h2>{rec ? d.recruiter.companyName : "Your next step"}</h2>
                  <p>
                    {rec
                      ? "Review each application before deciding. Scores are indicative."
                      : d.hasResume
                        ? "Review role requirements and compare your skills."
                        : "Upload your resume to add skills to your profile."}
                  </p>
                  <button
                    className="solid"
                    onClick={() =>
                      go(!rec && !d.hasResume ? "profile" : "jobs")
                    }
                  >
                    {rec
                      ? "Manage jobs"
                      : d.hasResume
                        ? "Browse jobs"
                        : "Add resume"}{" "}
                    →
                  </button>
                </article>
                {!rec &&
                  d.recommendedActions.map((a, i) => (
                    <article key={i}>
                      <h3>{a.title}</h3>
                      {a.description}
                    </article>
                  ))}
              </>
            )}
            {p && (
              <div className="profilelayout">
                <div className="identity">
                  <div className="monogram">{(user?.fullName||"P").slice(0,1).toUpperCase()}</div>
                  <h2>{user?.fullName}</h2>
                  <p>{rec?p.companyName:p.headline||"Candidate"}</p>
                  <span>{(rec?p.company?.location:p.location)||"Add your city"}</span>
                  {!rec&&<div className="profiletags">{p.skills.slice(0,6).map(skill=><span key={skill}>{skill}</span>)}</div>}
                </div>
                <div>
                <form
                  className="box"
                  onSubmit={submit(async (v) => {
                    if (rec)
                      v.company = {
                        ...p.company,
                        industry: v.industry,
                        location: v.location,
                      };
                    else v.skills = split(v.skills);
                    await request(
                      "/" + role + "s/me",
                      "PUT",
                      rec
                        ? {
                            recruiterName: v.recruiterName,
                            companyName: v.companyName,
                            company: v.company,
                          }
                        : v,
                    );
                  }, "Profile saved")}
                >
                  {!rec&&<a href="#/candidate/passport">Skill Evidence Passport ↗</a>}<h2 className="profileTitle">{rec?"Recruiter details":"Personal details"}</h2>
                  <Field
                    name={rec ? "recruiterName" : "fullName"}
                    label="Full name"
                    required
                    value={rec ? p.recruiterName : p.fullName}
                  />
                  <Field
                    name="location"
                    label="Location"
                    value={rec ? p.company.location : p.location}
                  />
                  {rec ? (
                    <>
                      <Field
                        name="companyName"
                        label="Company"
                        required
                        value={p.companyName}
                      />
                      <Field
                        name="industry"
                        label="Industry"
                        value={p.company.industry}
                      />
                    </>
                  ) : (
                    <>
                      <Field
                        name="headline"
                        label="Headline"
                        value={p.headline}
                      />
                      <Field
                        name="summary"
                        label="Summary"
                        type="area"
                        value={p.summary}
                      />
                      <Field
                        name="skills"
                        label="Skills (comma separated)"
                        value={p.skills.join(", ")}
                      />
                      <Field
                        name="experienceYears"
                        label="Years of experience"
                        type="number"
                        required
                        step="0.1"
                        min="0"
                        value={p.experienceYears}
                      />
                    </>
                  )}
                  <button className="solid">Save profile</button>
                </form>
                {!rec && (
                  <>
                    <form
                      className="box"
                      onSubmit={submit(
                        (v, fd) => request("/resumes", "POST", fd),
                        "Resume added. Review your extracted skills.",
                      )}
                    >
                      <Field
                        name="file"
                        label="Resume · PDF or DOCX up to 5 MB"
                        required
                        type="file"
                        accept=".pdf,.docx"
                      />
                      <button>Upload and merge skills</button>
                    </form>
                    {files.map(f=><Extraction key={f.id} file={f} download={download}/>)}
                </>
                )}
              </div></div>
            )}
            {filters && (
              <form
                className="row"
                onSubmit={submit((v) => {
                  turn(1);
                  search(
                    new URLSearchParams(
                      Object.entries(v).filter(([, s]) => s),
                    ).toString(),
                  );
                })}
              >
                <Field
                  name="q"
                  label="Search jobs"
                  placeholder="Title, skill or company"
                  value={new URLSearchParams(query).get("q")}
                />
                {["location", "category", "sortBy"].map((k) => (
                  <label key={k}>
                    {k === "sortBy" ? "Sort by" : k==="location"?"Location":"Category"}
                    <select
                      name={k}
                      defaultValue={new URLSearchParams(query).get(k) || ""}
                    >
                      {k !== "sortBy" && <option value="">All</option>}
                      {(k === "sortBy"
                        ? ["newest", "match", "salary"]
                        : k==="location"?locations(filters.locations):filters.categories
                      ).map((x) => (
                        <option key={x}>{x}</option>
                      ))}
                    </select>
                  </label>
                ))}
                <button className="solid">Search</button>
              </form>
            )}
            {jobs && (
              <>
                {!jobs.total && <p>No openings found. Try another city or choose All locations.</p>}
                {jobs.items.map((j) => (
                  <article key={j.id}>
                    <div className="row">
                      <h2>{j.title}</h2>
                      <button
                        onClick={() =>
                          act(
                            () =>
                              request(
                                "/saved-jobs/" + j.id,
                                j.saved ? "DELETE" : "POST",
                              ),
                            j.saved ? "Removed from saved" : "Job saved",
                          )
                        }
                      >
                        {j.saved ? "Unsave" : "Save job"}
                      </button>
                    </div>
                    <p>
                      {[
                        j.company,
                        j.location,
                        j.workMode,
                        j.employment,
                        j.salary,
                        j.experience,
                      ]
                        .filter(Boolean)
                        .join(" · ")}
                    </p>
                    <details>
                      <summary>Job description</summary>
                      <p>{j.description}</p>
                      {j.responsibilities.map((x, i) => (
                        <p key={i}>{x}</p>
                      ))}
                      Required · {list(j.requiredSkills)}
                      <p>Preferred · {list(j.preferredSkills)}</p>
                    </details>
                    <details><summary>Check fit</summary><Fit job={j}/></details>
                    {j.applied ? (
                      "Applied"
                    ) : j.status !== "open" ? (
                      "Closed"
                    ) : (
                      <button className="solid" onClick={()=>setApply(j)}>Apply</button>
                    )}
                  </article>
                ))}
                {filters && jobs.total > 10 && (
                  <div className="row">
                    <button disabled={num === 1} onClick={() => turn(num - 1)}>
                      Previous
                    </button>
                    {num} / {Math.ceil(jobs.total / 10)}
                    <button
                      disabled={num * 10 >= jobs.total}
                      onClick={() => turn(num + 1)}
                    >
                      Next
                    </button>
                  </div>
                )}
              </>
            )}
            {apps &&
              (!apps.total ? (
                <p>No applications yet.</p>
              ) : (
                apps.items.map((a) => (
                  <article className="trackcard" key={a.id}>
                    <div className="row"><div><h3>{a.job?.title||"Previous opening"}</h3>
                    {a.job?.company} · {date(a.appliedAt)}</div>
                    <strong className="stage">{stages[a.status]}</strong></div>
                    <details><summary>Track application</summary>
                      <Timeline app={a}/>
                    </details>
                    {a.job&&<ApplicationFit id={a.jobId}/>}{a.job&&<button onClick={()=>contact(a.id)}>Contact recruiter</button>}
                  </article>
                ))
              ))}
            {ready?.available===false?<p>Add skills in your <a href="#/candidate/profile">profile</a> to see career readiness.</p>:ready && (
              <>
                <label>
                  Target role
                  <select
                    value={target}
                    onChange={(e) => focus(e.target.value)}
                  >
                    <option value="">All roles</option>
                    {roleOptions}
                  </select>
                </label>
                <article>
                  <h2>
                    {ready.overallScore}% · {ready.level}
                  </h2>
                  <p>Strong skills · {list(ready.strongSkills)}</p>
                  <p>Skills to develop · {list(ready.missingSkills)}</p>
                  <button onClick={() => window.print()}>Print report</button>
                </article>
                {ready.recommendations.map((a, i) => (
                  <article key={i}>
                    <h3>{a.title}</h3>
                    <p>{a.description}</p>
                    {a.priority}
                  </article>
                ))}
              </>
            )}
            {page === "simulator" && (
              <>
                <p>
                  Compare two versions of your resume for the same role. Include
                  only skills you can demonstrate.
                </p>
                {roles.length ? (
                  <form
                    className="box"
                    onChange={() => result(null)}
                    onSubmit={submit(async (v, fd) => {
                      if (!v.improved.size) fd.delete("improved");
                      result(
                        (await request("/simulator/analyze", "POST", fd))
                          .result,
                      );
                    })}
                  >
                    <label>
                      Target job
                      <select required name="jobId">
                        {roleOptions}
                      </select>
                    </label>
                    <Field
                      label="Original resume"
                      type="file"
                      required
                      name="original"
                      accept=".pdf,.docx"
                    />
                    <Field
                      label="Revised resume (optional)"
                      type="file"
                      name="improved"
                      accept=".pdf,.docx"
                    />
                    <button className="solid">Analyze</button>
                  </form>
                ) : (
                  <p>No open roles yet.</p>
                )}
                {sim && (
                  <article>
                    <h2>
                      {sim.before.score}%{" "}
                      {sim.after && " → " + sim.after.score + "%"}
                    </h2>
                    <p>{sim.before.explanation}</p>
                    <p>{sim.after?.explanation}</p>
                    {sim.suggestions.map((s, i) => (
                      <p key={i}>{s.text}</p>
                    ))}
                  </article>
                )}
              </>
            )}
            {rec && page === "jobs" && (
              <>
                <button
                  className="solid"
                  onClick={() => {
                    form({});
                    pick("");
                  }}
                >
                  Post a job +
                </button>
                {edit && (
                  <form
                    key={edit.id || "new"}
                    className="box"
                    onSubmit={submit(async (v) => {
                      await request(
                        edit.id ? "/jobs/" + edit.id : "/jobs",
                        edit.id ? "PATCH" : "POST",
                        {
                          ...v,
                          requiredSkills: split(v.requiredSkills),
                          preferredSkills: split(v.preferredSkills),
                        },
                      );
                      form(null);
                    }, "Job saved")}
                  >
                    <Field
                      name="title"
                      label="Job title"
                      required
                      value={edit.title}
                    />
                    <Field
                      name="location"
                      label="Location"
                      required
                      value={edit.location}
                    />
                    <Field
                      name="workMode"
                      label="Work mode"
                      options={["On-site", "Hybrid", "Remote"]}
                      value={edit.workMode}
                    />
                    <Field
                      name="employment"
                      label="Employment"
                      options={[
                        "Full-time",
                        "Internship",
                        "Part-time",
                        "Contract",
                      ]}
                      value={edit.employment}
                    />
                    <Field
                      name="category"
                      label="Category"
                      required
                      value={edit.category || "General"}
                    />
                    <Field
                      name="experienceMin"
                      label="Minimum years"
                      type="number"
                      required
                      min="0"
                      value={edit.experienceMin || 0}
                    />
                    <Field
                      name="requiredSkills"
                      label="Required skills (comma separated)"
                      required
                      value={edit.requiredSkills?.join(", ")}
                    />
                    <Field
                      name="preferredSkills"
                      label="Preferred skills (comma separated)"
                      value={edit.preferredSkills?.join(", ")}
                    />
                    <Field
                      name="description"
                      label="Description"
                      type="area"
                      required
                      minLength="10"
                      value={edit.description}
                    />
                    <button className="solid">
                      {edit.id ? "Save changes" : "Publish job"}
                    </button>
                    <button type="button" onClick={() => form(null)}>
                      Cancel
                    </button>
                  </form>
                )}
                {!edit &&
                  !selected &&
                  jobList.map((j) => (
                    <article key={j.id}>
                      <h2>{j.title}</h2>
                      <p>
                        {j.status} · {j.location} · {j.workMode} · {j.employment} · {j.shortlistedCount}{" "}
                        shortlisted
                      </p>
                      <div className="row">
                        <button
                          className="solid"
                          onClick={() => {
                            pick(j.id);
                            choose([]);
                            show([]);
                          }}
                        >
                          {j.applicantCount ? "Review" : "Applicants"} ({j.applicantCount})
                        </button>
                        <button
                          onClick={() => {
                            form(j);
                            window.scrollTo(0, 0);
                          }}
                        >
                          Edit
                        </button>
                        <button
                          onClick={() =>
                            act(
                              () =>
                                request("/jobs/" + j.id, "PATCH", {
                                  status:
                                    j.status === "open" ? "closed" : "open",
                                }),
                              "Job updated",
                            )
                          }
                        >
                          {j.status === "open" ? "Close job" : "Reopen"}
                        </button>
                        {!j.applicantCount && (
                          <button
                            onClick={() =>
                              confirm("Delete this job?") &&
                              act(
                                () => request("/jobs/" + j.id, "DELETE"),
                                "Job deleted",
                              )
                            }
                          >
                            Delete
                          </button>
                        )}
                      </div>
                    </article>
                  ))}
                {people && (
                  <>
                    <article>
                      <button onClick={() => pick("")}>← All roles</button>
                      <h2>{people.jobTitle}</h2>
                      <p>
                        {people.total} {people.total===1?"applicant":"applicants"} · Review the evidence before
                        making a decision.
                      </p>
                      <button
                        disabled={ids.length < 2}
                        onClick={() =>
                          act(async () =>
                            show(
                              await request(
                                "/jobs/" +
                                  selected +
                                  "/compare?" +
                                  new URLSearchParams(
                                    ids.map((id) => ["applicationIds", id]),
                                  ),
                              ),
                            ),
                          )
                        }
                      >
                        Compare selected ({ids.length}/3)
                      </button>
                    </article>
                    {report.length > 0 && (
                      <>
                        <button onClick={() => show([])}>Close reports</button>
                        <div className="stats">
                          {report.map((r) => (
                            <article key={r.applicationId}>
                              <h3>{r.candidate.fullName}</h3>
                              {r.candidate.email}{r.coverNote&&<p>Cover note · {r.coverNote}</p>}
                              {r.candidate.skills.length?<Match m={r.match} />:<p>No skills submitted · Match unavailable</p>}
                              <p>
                                {r.qualifications.education} ·{" "}
                                {r.qualifications.experienceYears} years
                              </p>
                              {r.resumeId && (
                                <button onClick={() => download(r.resumeId)}>
                                  Submitted resume
                                </button>
                              )}
                            </article>
                          ))}
                        </div>
                      </>
                    )}
                    {people.items.map((a) => (
                      <article key={a.applicationId}>
                        <div className="row">
                          <h3>
                            #{a.rank||"—"} · {a.candidate.fullName}
                          </h3>
                          <strong className="stage">{stages[a.status]}</strong>
                        </div>
                        <button onClick={()=>contact(a.applicationId)}>Message candidate</button><SharedEvidence id={a.applicationId}/>
                        {a.candidate.skills.length?<Match m={a.match} />:<p>No skills submitted · Match unavailable</p>}
                        <div className="row">
                          <label>
                            <input
                              type="checkbox"
                              checked={ids.includes(a.applicationId)}
                              disabled={
                                ids.length >= 3 &&
                                !ids.includes(a.applicationId)
                              }
                              onChange={(e) =>
                                choose(
                                  e.target.checked
                                    ? [...ids, a.applicationId]
                                    : ids.filter((x) => x !== a.applicationId),
                                )
                              }
                            />{" "}
                            Compare
                          </label>
                          <button
                            onClick={() =>
                              act(async () => {
                                show([
                                  await request(
                                    "/applications/" +
                                      a.applicationId +
                                      "/report",
                                  ),
                                ]);
                                window.scrollTo(0, 0);
                              })
                            }
                          >
                            Report
                          </button>
                          {Object.keys(stages)
                            .filter((x) => x !== a.status)
                            .map((status) => (
                              <button
                                key={status}
                                onClick={() =>
                                  act(
                                    () =>
                                      request(
                                        "/applications/" +
                                          a.applicationId +
                                          "/status",
                                        "PATCH",
                                        { status },
                                      ),
                                    "Decision saved",
                                  )
                                }
                              >
                                {status === "shortlisted"
                                  ? "Shortlist"
                                  : status === "rejected"
                                    ? "Reject"
                                    : status==="reviewing"?"Start review":status==="applied"?"Reset to submitted":({interview:"Move to interview",offered:"Mark offer extended",hired:"Mark hired"})[status]}
                              </button>
                            ))}
                        </div>
                      </article>
                    ))}
                  </>
                )}
              </>
            )}
          </>
        )}
      </main>
      {busy && <aside>Working…</aside>}
    </div>
  );
}
