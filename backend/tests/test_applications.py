from tests.conftest import JOB, auth


def apply(client, cand, job, **extra):
    return client.post("/applications", json={"jobId": job["id"], **extra}, headers=cand["h"])


def test_apply_and_list(client, cand, job):
    assert client.put("/candidates/me",headers=cand["h"],json={"skills":["Python"]}).status_code == 200
    r = apply(client, cand, job, coverNote="Keen to join")
    assert r.status_code == 201
    a = r.json()
    assert a["status"] == "applied" and a["job"]["title"] == job["title"] and a["coverNote"] == "Keen to join"
    mine = client.get("/applications/me", headers=cand["h"]).json()
    assert mine["total"] == 1 and mine["items"][0]["id"] == a["id"]
    assert client.get("/applications/me", params={"status": "rejected"}, headers=cand["h"]).json()["total"] == 0


def test_duplicate_application_rejected(client, cand, job):
    assert client.put("/candidates/me",headers=cand["h"],json={"skills":["Python"]}).status_code == 200
    assert apply(client, cand, job).status_code == 201
    r = apply(client, cand, job)
    assert r.status_code == 409 and "already applied" in r.json()["detail"]


def test_apply_validation(client, cand, job):
    assert client.post("/applications", json={"jobId": "nope"}, headers=cand["h"]).status_code == 422
    assert client.post("/applications", json={"jobId": "64b000000000000000000000"}, headers=cand["h"]).status_code == 404
    assert client.post("/applications", json={}, headers=cand["h"]).status_code == 422
    assert apply(client, cand, job, resumeId="64b000000000000000000000").status_code == 404
    assert apply(client, cand, job, coverNote="x" * 2001).status_code == 422
    assert client.post("/applications", json={"jobId": job["id"]}).status_code == 401


def test_recruiter_ranks_applicants_and_updates_status(client, rec, cand, cand2, job):
    client.put("/candidates/me", headers=cand["h"], json={"skills": ["React", "TypeScript", "CSS", "Testing", "REST APIs"], "experienceYears": 6, "headline": "FE Eng"})
    client.put("/candidates/me", headers=cand2["h"], json={"skills": ["React"], "experienceYears": 1})
    a2 = apply(client, cand2, job).json()
    a1 = apply(client, cand, job).json()
    data = client.get(f"/jobs/{job['id']}/applicants", headers=rec["h"]).json()
    assert data["total"] == 2 and [i["candidate"]["fullName"] for i in data["items"]] == ["Test Candidate", "Second Candidate"]
    top = data["items"][0]
    assert top["rank"] == 1 and top["match"]["score"] > data["items"][1]["match"]["score"]
    assert top["match"]["explanation"].startswith("Test Candidate covers 5 of 5")
    assert top["candidate"]["headline"] == "FE Eng"
    # shortlist / reject / clear
    r = client.patch(f"/applications/{a1['id']}/status", json={"status": "shortlisted"}, headers=rec["h"])
    assert r.status_code == 200 and r.json()["status"] == "shortlisted"
    client.patch(f"/applications/{a2['id']}/status", json={"status": "rejected"}, headers=rec["h"])
    sl = client.get(f"/jobs/{job['id']}/applicants", params={"status": "shortlisted"}, headers=rec["h"]).json()
    assert sl["total"] == 1 and sl["items"][0]["rank"] == 1
    assert client.get("/applications/me", headers=cand["h"]).json()["items"][0]["status"] == "shortlisted"
    client.patch(f"/applications/{a1['id']}/status", json={"status": "applied"}, headers=rec["h"])
    d = client.get("/recruiters/me/dashboard", headers=rec["h"]).json()["stats"]
    assert d["rejected"] == 1 and d["shortlisted"] == 0 and d["pending"] == 1


def test_status_validation_and_authorisation(client, rec, rec2, cand, cand2, job):
    assert client.put("/candidates/me",headers=cand["h"],json={"skills":["Python"]}).status_code == 200
    a = apply(client, cand, job).json()
    for bad in ["unknown-stage", "", None]:
        assert client.patch(f"/applications/{a['id']}/status", json={"status": bad}, headers=rec["h"]).status_code == 422
    assert client.patch(f"/applications/{a['id']}/status", json={"status": "shortlisted"}, headers=cand["h"]).status_code == 403
    assert client.patch(f"/applications/{a['id']}/status", json={"status": "shortlisted"}, headers=rec2["h"]).status_code == 404
    assert client.patch("/applications/64b000000000000000000000/status", json={"status": "rejected"}, headers=rec["h"]).status_code == 404
    # visibility: owner candidate + owning recruiter only
    assert client.get(f"/applications/{a['id']}", headers=cand["h"]).status_code == 200
    assert client.get(f"/applications/{a['id']}", headers=rec["h"]).status_code == 200
    assert client.get(f"/applications/{a['id']}", headers=cand2["h"]).status_code == 404
    assert client.get(f"/applications/{a['id']}", headers=rec2["h"]).status_code == 404
    assert client.get(f"/applications/{a['id']}/report", headers=rec2["h"]).status_code == 404
    assert client.get(f"/applications/{a['id']}/report", headers=cand["h"]).status_code == 403


def test_applicant_report_and_compare(client, rec, cand, cand2, job):
    client.put("/candidates/me", headers=cand["h"], json={"skills": ["React", "CSS"], "experienceYears": 2, "education": [{"degree": "B.Sc", "field": "CS"}]})
    client.put("/candidates/me", headers=cand2["h"], json={"skills": ["React", "TypeScript", "CSS", "Testing", "REST APIs"], "experienceYears": 6})
    a1, a2 = apply(client, cand, job).json(), apply(client, cand2, job).json()
    rep = client.get(f"/applications/{a1['id']}/report", headers=rec["h"]).json()
    assert rep["jobTitle"] == job["title"]
    assert rep["skillGap"]["requiredHeld"] == ["React", "CSS"]
    assert rep["skillGap"]["requiredMissing"] == ["TypeScript", "Testing", "REST APIs"]
    assert rep["qualifications"] == {"education": "B.Sc CS", "experienceYears": 2.0, "experienceTarget": 5}
    assert {s["skill"] for s in rep["suggestions"]} == {"TypeScript", "Testing", "REST APIs"}
    assert rep["simulation"]["before"] == rep["simulation"]["now"] and rep["simulation"]["delta"] == 0   # no resume history yet
    cmp = client.get(f"/jobs/{job['id']}/compare", params=[("applicationIds", a1["id"]), ("applicationIds", a2["id"])], headers=rec["h"])
    assert cmp.status_code == 200 and len(cmp.json()) == 2
    assert client.get(f"/jobs/{job['id']}/compare", params=[("applicationIds", a1["id"])], headers=rec["h"]).status_code == 422
    assert client.get(f"/jobs/{job['id']}/compare", params=[("applicationIds", i) for i in [a1["id"]] * 4], headers=rec["h"]).status_code == 422
    assert client.get(f"/jobs/{job['id']}/compare", params=[("applicationIds", a1["id"]), ("applicationIds", "64b000000000000000000000")], headers=rec["h"]).status_code == 404


def test_saved_jobs_lifecycle(client, cand, cand2, job):
    assert client.get("/saved-jobs", headers=cand["h"]).json() == {"items": [], "total": 0}
    assert client.post(f"/saved-jobs/{job['id']}", headers=cand["h"]).status_code == 201
    assert client.post(f"/saved-jobs/{job['id']}", headers=cand["h"]).status_code == 201     # idempotent
    s = client.get("/saved-jobs", headers=cand["h"]).json()
    assert s["total"] == 1 and s["items"][0]["id"] == job["id"] and s["items"][0]["saved"] is True
    assert client.get("/saved-jobs", headers=cand2["h"]).json()["total"] == 0               # per-candidate
    assert client.delete(f"/saved-jobs/{job['id']}", headers=cand["h"]).json()["saved"] is False
    assert client.delete(f"/saved-jobs/{job['id']}", headers=cand["h"]).status_code == 200  # idempotent
    assert client.get("/saved-jobs", headers=cand["h"]).json()["total"] == 0
    assert client.post("/saved-jobs/64b000000000000000000000", headers=cand["h"]).status_code == 404
    assert client.post("/saved-jobs/bad-id", headers=cand["h"]).status_code == 422
