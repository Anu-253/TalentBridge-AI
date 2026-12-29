"""Live end-to-end smoke test against a RUNNING server (e.g. uvicorn + your Atlas DB).

    python scripts/smoke_test.py [BASE_URL]        # default http://127.0.0.1:8000

Creates uniquely-named throwaway accounts/jobs (email prefix 'smoke-'); safe to re-run.
Exit code 0 = every step passed.  Writes sample responses to docs/sample_responses.json.
"""
import io
import json
import sys
import time
import uuid

import httpx

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
tag = uuid.uuid4().hex[:8]
samples: dict = {}
failures = 0


def step(name, resp, expect, key=None):
    global failures
    ok = resp.status_code in (expect if isinstance(expect, tuple) else (expect,))
    print(f"{'PASS' if ok else 'FAIL'}  {resp.status_code}  {name}")
    if not ok:
        failures += 1
        print("      ", resp.text[:300])
    elif key:
        try:
            samples[key] = {"request": f"{resp.request.method} {resp.request.url.path}", "status": resp.status_code, "response": resp.json()}
        except Exception:
            pass
    return resp


def pdf_bytes(lines):
    from reportlab.pdfgen import canvas
    buf = io.BytesIO(); c = canvas.Canvas(buf); y = 800
    for ln in lines:
        c.drawString(50, y, ln); y -= 18
    c.save(); return buf.getvalue()


c = httpx.Client(base_url=BASE, timeout=30)
H = lambda t: {"Authorization": f"Bearer {t}"}

step("health (DB ping)", c.get("/health"), 200, "health")
step("ai status", c.get("/ai/status"), 200, "ai_status")
rr = step("recruiter register", c.post("/auth/recruiter/register", json={"recruiterName": "Smoke Rec", "companyName": f"Smoke Co {tag}", "email": f"smoke-rec-{tag}@example.com", "password": "Passw0rd!", "confirmPassword": "Passw0rd!"}), 201, "recruiter_register")
cr = step("candidate register", c.post("/auth/candidate/register", json={"fullName": "Smoke Cand", "email": f"smoke-cand-{tag}@example.com", "password": "Passw0rd!", "confirmPassword": "Passw0rd!"}), 201, "candidate_register")
rt, ct = rr.json()["accessToken"], cr.json()["accessToken"]
step("duplicate email -> 409", c.post("/auth/candidate/register", json={"fullName": "Smoke Cand", "email": f"smoke-cand-{tag}@example.com", "password": "Passw0rd!"}), 409)
step("candidate login", c.post("/auth/candidate/login", json={"email": f"smoke-cand-{tag}@example.com", "password": "Passw0rd!"}), 200)
step("wrong password -> 401", c.post("/auth/candidate/login", json={"email": f"smoke-cand-{tag}@example.com", "password": "nope"}), 401)
step("no token -> 401", c.get("/candidates/me"), 401)
step("candidate on recruiter route -> 403", c.get("/recruiters/me", headers=H(ct)), 403)

step("candidate profile update", c.put("/candidates/me", headers=H(ct), json={"headline": "Frontend Engineer", "location": "Bengaluru", "skills": ["React", "CSS", "Python"], "experienceYears": 3, "education": [{"degree": "B.Tech", "field": "Computer Science"}]}), 200, "candidate_update")
step("recruiter profile update", c.put("/recruiters/me", headers=H(rt), json={"company": {"industry": "SaaS", "website": "https://example.com"}}), 200)
job = step("create job", c.post("/jobs", headers=H(rt), json={"title": f"Senior Frontend Engineer {tag}", "location": "Bengaluru", "workMode": "Hybrid", "employment": "Full-time", "category": "Frontend", "experienceMin": 5, "salaryMin": 20, "salaryMax": 30, "requiredSkills": ["React", "TypeScript", "CSS", "Testing", "REST APIs"], "preferredSkills": ["GraphQL", "Accessibility", "Next.js"], "description": "Build great interfaces for our product.", "responsibilities": ["Build UI"]}), 201, "job_create").json()
jid = job["id"]
step("job validation -> 422", c.post("/jobs", headers=H(rt), json={"title": "x"}), 422)
step("candidate create job -> 403", c.post("/jobs", headers=H(ct), json={}), 403)
step("browse+search jobs (candidate)", c.get("/jobs", headers=H(ct), params={"q": tag, "sortBy": "match"}), 200, "jobs_list")
step("job filters", c.get("/jobs/filters", headers=H(ct)), 200)
step("job detail", c.get(f"/jobs/{jid}", headers=H(ct)), 200)
step("update job", c.patch(f"/jobs/{jid}", headers=H(rt), json={"salaryMax": 35}), 200)
step("save job", c.post(f"/saved-jobs/{jid}", headers=H(ct)), 201)
step("list saved", c.get("/saved-jobs", headers=H(ct)), 200)

up = step("upload resume (PDF)", c.post("/resumes", headers=H(ct), files={"file": ("cv.pdf", pdf_bytes(["Smoke Cand", "4 years of experience", "React, TypeScript, CSS3, Node, REST API, MySQL"]), "application/pdf")}), 201, "resume_upload")
rid = up.json()["id"]
step("bad file type -> 415", c.post("/resumes", headers=H(ct), files={"file": ("x.exe", b"MZ", "application/octet-stream")}), 415)
step("list resumes", c.get("/resumes", headers=H(ct)), 200)
step("resume detail", c.get(f"/resumes/{rid}", headers=H(ct)), 200)

app = step("apply", c.post("/applications", headers=H(ct), json={"jobId": jid, "coverNote": "Hello"}), 201, "apply").json()
step("duplicate apply -> 409", c.post("/applications", headers=H(ct), json={"jobId": jid}), 409)
step("my applications", c.get("/applications/me", headers=H(ct)), 200)
step("ranked applicants", c.get(f"/jobs/{jid}/applicants", headers=H(rt)), 200, "applicants")
step("applicant report", c.get(f"/applications/{app['id']}/report", headers=H(rt)), 200, "applicant_report")
step("shortlist", c.patch(f"/applications/{app['id']}/status", headers=H(rt), json={"status": "shortlisted"}), 200, "status_update")
step("invalid status -> 422", c.patch(f"/applications/{app['id']}/status", headers=H(rt), json={"status": "hired"}), 422)
step("recruiter dashboard", c.get("/recruiters/me/dashboard", headers=H(rt)), 200, "recruiter_dashboard")
step("candidate dashboard", c.get("/candidates/me/dashboard", headers=H(ct)), 200, "candidate_dashboard")
step("career readiness", c.get("/candidates/me/readiness", headers=H(ct)), 200, "readiness")
step("simulator roles", c.get("/simulator/roles", headers=H(ct)), 200)
step("simulator analyze", c.post("/simulator/analyze", headers=H(ct), data={"jobId": jid}, files={"improved": ("b.pdf", pdf_bytes(["React TypeScript CSS Testing REST API", "6 years experience"]), "application/pdf")}), 200, "simulator")
step("unsave", c.delete(f"/saved-jobs/{jid}", headers=H(ct)), 200)
step("delete job w/ applications -> 409", c.delete(f"/jobs/{jid}", headers=H(rt)), 409)
step("delete job (force)", c.delete(f"/jobs/{jid}", params={"force": True}, headers=H(rt)), 204)
step("docs page", c.get("/docs"), 200)

try:
    import pathlib
    out = pathlib.Path(__file__).resolve().parent.parent / "docs" / "sample_responses.json"
    for v in samples.values():  # never persist tokens
        r = v["response"]
        if isinstance(r, dict) and "accessToken" in r:
            r["accessToken"] = "<jwt>"
    out.write_text(json.dumps(samples, indent=2, default=str))
except Exception as e:
    print("could not write samples:", e)
print(f"\n{'ALL STEPS PASSED' if not failures else str(failures) + ' STEP(S) FAILED'}")
sys.exit(1 if failures else 0)
