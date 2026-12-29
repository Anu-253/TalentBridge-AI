import copy

from tests.conftest import JOB, auth


def post(client, rec, **over):
    body = {**copy.deepcopy(JOB), **over}
    return client.post("/jobs", json=body, headers=rec["h"])


def test_create_job_canonical_fields_and_defaults(client, rec):
    r = post(client, rec)
    assert r.status_code == 201
    j = r.json()
    assert j["company"] == "Acme Corp"                       # defaults to recruiter's company
    assert j["experience"] == "5+ years" and j["salary"] == "20\u201330 LPA"   # generated display text
    assert j["status"] == "open" and j["posted"] == "just now" and j["applicantCount"] == 0
    assert j["requiredSkills"] == ["React", "TypeScript", "CSS", "Testing", "REST APIs"]
    # every field the candidate JobMatching.jsx reads is present
    for k in ["id", "title", "company", "location", "workMode", "experience", "salary", "employment", "category",
              "posted", "requiredSkills", "preferredSkills", "description", "responsibilities"]:
        assert k in j, k


def test_display_text_variants_and_explicit_text(client, rec):
    j = post(client, rec, experienceMin=0, experienceMax=1, salaryMin=5, salaryMax=8).json()
    assert j["experience"] == "0\u20131 years" and j["salary"] == "5\u20138 LPA"
    j = post(client, rec, experienceMin=0, experienceMax=None, salaryMin=None, salaryMax=None).json()
    assert j["experience"] == "Fresher" and j["salary"] is None
    j = post(client, rec, experience="Fresher / 0-1 yrs", salary="Competitive").json()
    assert j["experience"] == "Fresher / 0-1 yrs" and j["salary"] == "Competitive"


def test_company_override_and_skill_normalisation(client, rec):
    j = post(client, rec, company="Stripe", requiredSkills=["reactjs", "React", "node"]).json()
    assert j["company"] == "Stripe" and j["requiredSkills"] == ["React", "Node.js"]


def test_job_validation(client, rec):
    for bad in [{"title": "ab"}, {"requiredSkills": []}, {"description": "short"}, {"workMode": "Moon"},
                {"employment": "Slave"}, {"experienceMin": -1}, {"experienceMin": 5, "experienceMax": 2},
                {"salaryMin": 10, "salaryMax": 5}, {"location": ""}]:
        assert post(client, rec, **bad).status_code == 422, bad


def test_candidate_cannot_create_update_delete(client, cand, rec, job):
    assert client.post("/jobs", json=JOB, headers=cand["h"]).status_code == 403
    assert client.patch(f"/jobs/{job['id']}", json={"title": "Hacked"}, headers=cand["h"]).status_code == 403
    assert client.delete(f"/jobs/{job['id']}", headers=cand["h"]).status_code == 403


def test_recruiter_cannot_modify_another_recruiters_job(client, rec, rec2, job):
    assert client.patch(f"/jobs/{job['id']}", json={"title": "Hijacked"}, headers=rec2["h"]).status_code == 403
    assert client.delete(f"/jobs/{job['id']}", headers=rec2["h"]).status_code == 403
    assert client.get(f"/jobs/{job['id']}/applicants", headers=rec2["h"]).status_code == 403
    assert client.get(f"/jobs/{job['id']}", headers=rec2["h"]).json()["title"] == "Senior Frontend Engineer"


def test_update_job_partial_and_regenerates_display_text(client, rec, job):
    r = client.patch(f"/jobs/{job['id']}", headers=rec["h"], json={"title": "Staff Frontend Engineer", "salaryMax": 40, "experienceMin": 6})
    assert r.status_code == 200
    j = r.json()
    assert j["title"] == "Staff Frontend Engineer" and j["salary"] == "20\u201340 LPA" and j["experience"] == "6+ years"
    assert j["location"] == "Bengaluru"                                     # untouched
    bad = client.patch(f"/jobs/{job['id']}", headers=rec["h"], json={"salaryMax": 5})   # below existing salaryMin=20
    assert bad.status_code == 422
    assert client.patch(f"/jobs/{job['id']}", headers=rec["h"], json={"workMode": "Nope"}).status_code == 422


def test_job_not_found_and_bad_id(client, rec):
    assert client.get("/jobs/64b000000000000000000000", headers=rec["h"]).status_code == 404
    assert client.get("/jobs/not-an-id", headers=rec["h"]).status_code == 422
    assert client.patch("/jobs/64b000000000000000000000", json={"title": "Abc"}, headers=rec["h"]).status_code == 404


def test_delete_blocked_when_applications_exist_unless_forced(client, rec, cand, job):
    assert client.put("/candidates/me",headers=cand["h"],json={"skills":["Python"]}).status_code == 200
    client.post("/applications", json={"jobId": job["id"]}, headers=cand["h"])
    r = client.delete(f"/jobs/{job['id']}", headers=rec["h"])
    assert r.status_code == 409
    assert client.delete(f"/jobs/{job['id']}?force=true", headers=rec["h"]).status_code == 204
    assert client.get(f"/jobs/{job['id']}", headers=rec["h"]).status_code == 404
    assert client.get("/applications/me", headers=cand["h"]).json()["total"] == 0


def test_delete_job_without_applications(client, rec, job):
    assert client.delete(f"/jobs/{job['id']}", headers=rec["h"]).status_code == 204


def test_closed_job_hidden_from_browse_and_apply(client, rec, cand, job):
    assert client.patch(f"/jobs/{job['id']}", json={"status": "closed"}, headers=rec["h"]).status_code == 200
    assert client.get("/jobs", headers=cand["h"]).json()["total"] == 0
    assert client.get(f"/jobs/{job['id']}", headers=cand["h"]).status_code == 404
    assert client.post("/applications", json={"jobId": job["id"]}, headers=cand["h"]).status_code == 409
    assert client.get(f"/jobs/{job['id']}", headers=rec["h"]).status_code == 200        # owner still sees it


def _seed_catalogue(client, rec):
    specs = [
        dict(title="Python Backend Developer", location="Bengaluru", category="Backend", employment="Full-time",
             workMode="Remote", requiredSkills=["Python", "SQL"], preferredSkills=[], experienceMin=0, salaryMin=4, salaryMax=6),
        dict(title="Java Developer", location="Hyderabad", category="Backend", employment="Full-time",
             workMode="Hybrid", requiredSkills=["Java", "SQL"], preferredSkills=[], experienceMin=2, salaryMin=8, salaryMax=12),
        dict(title="React Intern", location="Mysore", category="Frontend", employment="Internship",
             workMode="On-site", requiredSkills=["React", "JavaScript"], preferredSkills=[], experienceMin=0, salaryMin=2, salaryMax=3),
    ]
    return [post(client, rec, **s).json() for s in specs]


def test_search_filter_sort_pagination(client, rec, cand):
    _seed_catalogue(client, rec)
    g = lambda **p: client.get("/jobs", params=p, headers=cand["h"]).json()
    assert g()["total"] == 3
    assert [i["title"] for i in g(q="python")["items"]] == ["Python Backend Developer"]
    assert g(q="REACT")["total"] == 1                                  # case-insensitive, matches skills too
    assert g(q="acme")["total"] == 3                                   # matches company
    assert g(q="c++ (")["total"] == 0                                  # regex metacharacters are escaped, no crash
    assert g(category="Backend")["total"] == 2 and g(category="All")["total"] == 3
    assert g(location="hyderabad")["total"] == 1 and g(location="All")["total"] == 3
    assert g(employment="Internship")["total"] == 1 and g(workMode="Remote")["total"] == 1
    assert g(maxExperience=0)["total"] == 2
    assert g(minSalary=10)["total"] == 1
    assert [i["title"] for i in g(sortBy="salary")["items"]][0] == "Java Developer"
    p = g(pageSize=2, page=2)
    assert p["total"] == 3 and len(p["items"]) == 1 and p["page"] == 2
    assert client.get("/jobs", params={"pageSize": 1000}, headers=cand["h"]).status_code == 422
    assert client.get("/jobs", params={"sortBy": "bogus"}, headers=cand["h"]).status_code == 422
    f = client.get("/jobs/filters", headers=cand["h"]).json()
    assert f["categories"] == ["Backend", "Frontend"] and "Hyderabad" in f["locations"]


def test_candidate_sees_match_saved_applied_and_match_sort(client, rec, cand):
    client.put("/candidates/me", headers=cand["h"], json={"skills": ["Python", "SQL"], "experienceYears": 0})
    jobs = _seed_catalogue(client, rec)
    items = client.get("/jobs", params={"sortBy": "match"}, headers=cand["h"]).json()["items"]
    assert items[0]["title"] == "Python Backend Developer"
    m = items[0]["match"]
    assert m["matched"] == ["Python", "SQL"] and m["missing"] == [] and m["score"] == m["percentage"]
    assert m["explanation"].startswith("You cover 2 of 2")
    assert items[0]["saved"] is False and items[0]["applied"] is False
    client.post(f"/saved-jobs/{jobs[0]['id']}", headers=cand["h"])
    client.post("/applications", json={"jobId": jobs[0]["id"]}, headers=cand["h"])
    first = client.get(f"/jobs/{jobs[0]['id']}", headers=cand["h"]).json()
    assert first["saved"] is True and first["applied"] is True and first["match"]["score"] == m["score"]
    assert [i["title"] for i in client.get("/jobs", params={"savedOnly": True}, headers=cand["h"]).json()["items"]] == ["Python Backend Developer"]
    # recruiters browse without a match block
    assert client.get("/jobs", headers=rec["h"]).json()["items"][0]["match"] is None


def test_my_jobs_with_applicant_counts_and_dashboard(client, rec, rec2, cand, cand2, job):
    assert client.put("/candidates/me",headers=cand2["h"],json={"skills":["Java"]}).status_code == 200
    assert client.put("/candidates/me",headers=cand["h"],json={"skills":["Python"]}).status_code == 200
    client.post("/applications", json={"jobId": job["id"]}, headers=cand["h"])
    client.post("/applications", json={"jobId": job["id"]}, headers=cand2["h"])
    mine = client.get("/recruiters/me/jobs", headers=rec["h"]).json()
    assert mine["total"] == 1 and mine["items"][0]["applicantCount"] == 2
    assert client.get("/recruiters/me/jobs", headers=rec2["h"]).json()["total"] == 0
    d = client.get("/recruiters/me/dashboard", headers=rec["h"]).json()
    assert d["stats"] == {"openRoles": 1, "totalJobs": 1, "totalApplicants": 2, "pending": 2, "reviewing": 0, "shortlisted": 0, "rejected": 0}
    assert d["jobs"][0]["applicantCount"] == 2 and d["recruiter"]["companyName"] == "Acme Corp"
