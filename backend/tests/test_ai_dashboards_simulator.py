import httpx
import pytest

from app.config.settings import Settings
from app.services.ai.base import AIServiceError
from app.services.ai.factory import build_ai_service
from app.services.ai.http_provider import HttpAIService
from app.services.ai.types import CandidateProfile, JobProfile
from tests.conftest import JOB, auth, make_pdf


def test_ai_status_is_honest_about_mock(client, cand):
    s = client.get("/ai/status").json()
    assert s["provider"] == "mock-deterministic" and s["mlConnected"] is False
    assert s["scoring"]["weights"] == {"required": 70.0, "preferred": 15.0, "experience": 15.0}
    assert "provisional" in s["scoring"]["status"]


def test_candidate_dashboard_uses_real_data(client, cand, rec, job):
    client.put("/candidates/me", headers=cand["h"], json={"skills": ["React", "CSS", "Python"], "experienceYears": 3})
    client.post("/applications", json={"jobId": job["id"]}, headers=cand["h"])
    client.post(f"/saved-jobs/{job['id']}", headers=cand["h"])
    d = client.get("/candidates/me/dashboard", headers=cand["h"]).json()
    assert d["candidate"]["fullName"] == "Test Candidate"
    assert d["skills"]["identified"] == 3
    levels = {s["name"]: s["level"] for s in d["skills"]["items"]}
    assert levels["React"] == "Strong" and levels["Python"] == "Good" and levels["TypeScript"] == "Needs improvement"
    assert d["skills"]["strong"] == 2 and d["skills"]["good"] == 1 and d["skills"]["needsImprovement"] == 3
    assert d["applications"] == {"total": 1, "applied": 1, "reviewing": 0, "shortlisted": 0, "rejected": 0}
    assert d["savedJobs"] == 1 and d["hasResume"] is False and d["openJobs"] == 1
    assert d["readiness"]["basedOnJobs"] == 1 and d["readiness"]["change"] is None
    assert d["recommendedActions"] and d["recommendedActions"][0]["priority"] == "High Priority"
    assert d["provider"] == "mock-deterministic"


def test_dashboard_with_no_jobs_or_skills_is_safe(client, cand):
    d = client.get("/candidates/me/dashboard", headers=cand["h"]).json()
    assert d["readiness"]["score"] is None and d["skills"]["items"] == [] and d["jobMatches"] == 0


def test_career_readiness_report_overall_and_target(client, cand, rec, job):
    client.put("/candidates/me", headers=cand["h"], json={"skills": ["React", "TypeScript"], "experienceYears": 5})
    r = client.get("/candidates/me/readiness", headers=cand["h"]).json()
    assert r["strongSkills"] == ["React", "TypeScript"] and set(r["missingSkills"]) == {"CSS", "Testing", "REST APIs"}
    assert r["level"] in ("Ready now", "Nearly ready", "Developing") and r["provider"] == "mock-deterministic"
    assert all({"skill", "title", "description", "priority", "duration"} <= set(x) for x in r["recommendations"])
    t = client.get("/candidates/me/readiness", params={"targetJobId": job["id"]}, headers=cand["h"]).json()
    assert t["targetJobId"] == job["id"] and t["overallScore"] == r["overallScore"]    # single job -> same score
    assert client.get("/candidates/me/readiness", params={"targetJobId": "64b000000000000000000000"}, headers=cand["h"]).status_code == 404
    assert client.get("/candidates/me/readiness", params={"targetJobId": "bad"}, headers=cand["h"]).status_code == 422


def test_readiness_snapshots_and_progress(client, db, cand, rec, job):
    from datetime import timedelta
    client.put("/candidates/me", headers=cand["h"], json={"skills": ["React"], "experienceYears": 1})
    client.get("/candidates/me/readiness", headers=cand["h"])
    client.get("/candidates/me/readiness", headers=cand["h"])
    assert db.skill_reports.count_documents({"type": "readiness"}) == 1                   # at most one per 24h
    old = db.skill_reports.find_one({})
    db.skill_reports.update_one({"_id": old["_id"]}, {"$set": {"createdAt": old["createdAt"] - timedelta(days=3)}})
    client.put("/candidates/me", headers=cand["h"], json={"skills": ["React", "TypeScript", "CSS", "Testing", "REST APIs"], "experienceYears": 6})
    r = client.get("/candidates/me/readiness", headers=cand["h"]).json()
    assert r["readinessChange"] == r["overallScore"] - old["score"] and r["readinessChange"] > 0
    assert r["profileImprovement"] == r["readinessChange"]


def test_simulator_with_uploads(client, cand, rec, job):
    orig = make_pdf(["Python developer", "2 years experience"])
    better = make_pdf(["React TypeScript CSS Testing REST API", "6 years experience"])
    r = client.post("/simulator/analyze", headers=cand["h"],
                    data={"jobId": job["id"]}, files={"original": ("a.pdf", orig, "application/pdf"), "improved": ("b.pdf", better, "application/pdf")})
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["resolvedFrom"] == "jobId" and b["originalSource"] == "upload" and b["improvedSource"] == "upload"
    res = b["result"]
    assert res["before"]["score"] < res["after"]["score"] and res["delta"] == res["after"]["score"] - res["before"]["score"]
    assert "Python" in res["skillsRemoved"] and "React" in res["skillsAdded"]
    assert res["provider"] == "mock-deterministic" and "Do not add skills you do not have" in res["suggestions"][0]["text"] if res["suggestions"] else True
    assert "never add qualifications" in b["notice"]


def test_simulator_only_original_gives_suggestions_for_gaps(client, cand, rec, job):
    r = client.post("/simulator/analyze", headers=cand["h"], data={"jobId": job["id"]},
                    files={"original": ("a.pdf", make_pdf(["React developer"]), "application/pdf")}).json()
    assert r["result"]["after"] is None and r["result"]["delta"] is None
    assert {s["skill"] for s in r["result"]["suggestions"]} >= {"TypeScript", "Testing"}
    assert all("genuinely have" in s["text"] for s in r["result"]["suggestions"])


def test_simulator_target_role_resolution_and_fallbacks(client, cand, rec, job):
    r = client.post("/simulator/analyze", headers=cand["h"], data={"targetRole": "Frontend Developer"})
    assert r.status_code == 200 and r.json()["job"]["id"] == job["id"] and r.json()["originalSource"] == "profile"
    assert client.post("/simulator/analyze", headers=cand["h"], data={"targetRole": "Astronaut"}).status_code == 404
    assert client.post("/simulator/analyze", headers=cand["h"], data={}).status_code == 422
    assert client.post("/simulator/analyze", headers=cand["h"], data={"jobId": "64b000000000000000000000"}).status_code == 404
    assert client.post("/simulator/analyze", headers=rec["h"], data={"jobId": job["id"]}).status_code == 403
    roles = client.get("/simulator/roles", headers=cand["h"]).json()
    assert roles == [{"jobId": job["id"], "title": job["title"], "company": "Acme Corp"}]


def test_simulator_with_stored_resumes_and_bad_files(client, cand, rec, job):
    a = client.post("/resumes", headers=cand["h"], files={"file": ("a.pdf", make_pdf(["Python"]), "application/pdf")}).json()["id"]
    b = client.post("/resumes", headers=cand["h"], files={"file": ("b.pdf", make_pdf(["Python React TypeScript"]), "application/pdf")}).json()["id"]
    r = client.post("/simulator/analyze", headers=cand["h"], data={"jobId": job["id"], "originalResumeId": a, "improvedResumeId": b}).json()
    assert r["originalSource"] == f"resume:{a}" and r["result"]["delta"] > 0
    r = client.post("/simulator/analyze", headers=cand["h"], data={"jobId": job["id"]}).json()
    assert r["originalSource"] == "latest-resume"
    assert client.post("/simulator/analyze", headers=cand["h"], data={"jobId": job["id"], "originalResumeId": "64b000000000000000000000"}).status_code == 404
    bad = client.post("/simulator/analyze", headers=cand["h"], data={"jobId": job["id"]}, files={"original": ("x.exe", b"MZ", "application/octet-stream")})
    assert bad.status_code == 415


def test_simulator_does_not_use_other_candidates_resume(client, cand, cand2, job):
    rid = client.post("/resumes", headers=cand["h"], files={"file": ("a.pdf", make_pdf(["Python"]), "application/pdf")}).json()["id"]
    assert client.post("/simulator/analyze", headers=cand2["h"], data={"jobId": job["id"], "originalResumeId": rid}).status_code == 404


# ---- provider layer ------------------------------------------------------------
def _settings(**kw):
    return Settings(jwt_secret="x" * 40, **kw)


def test_factory_selects_provider_and_validates():
    assert build_ai_service(_settings()).provider_name == "mock-deterministic"
    with pytest.raises(AIServiceError):
        build_ai_service(_settings(ai_provider="http", ai_service_url=""))
    with pytest.raises(RuntimeError):
        build_ai_service(_settings(ai_provider="gpt"))
    assert build_ai_service(_settings(ai_provider="http", ai_service_url="http://ai.local")).provider_name == "http"


MATCH_PAYLOAD = dict(score=77, matchLevel="Moderate Match", readinessLevel="Nearly ready", requiredCoverage=80,
                     requiredMatched=["a"], requiredMissing=[], preferredMatched=[], preferredMissing=[],
                     experienceMet=True, explanation="remote says hi", provider="member4-model")


def test_http_provider_follows_contract_and_maps_errors():
    seen = {}

    def handler(req: httpx.Request):
        seen["path"], seen["body"] = req.url.path, req.read()
        if req.url.path == "/v1/match":
            return httpx.Response(200, json=MATCH_PAYLOAD)
        if req.url.path == "/v1/parse-resume":
            return httpx.Response(200, json={"nonsense": True, "skills": "not-a-list"})
        return httpx.Response(500)

    ai = HttpAIService("http://ai.local", transport=httpx.MockTransport(handler))
    m = ai.match(CandidateProfile(skills=["a"]), JobProfile(title="t", requiredSkills=["a"]))
    assert seen["path"] == "/v1/match" and m.score == 77 and m.provider == "member4-model"
    assert b'"candidate"' in seen["body"] and b'"job"' in seen["body"]
    with pytest.raises(AIServiceError, match="invalid response"):
        ai.parse_resume("text")
    with pytest.raises(AIServiceError, match="request failed"):
        ai.skill_gap(CandidateProfile(), JobProfile())


def test_ai_failure_becomes_502_not_500(client, cand, rec, job):
    assert client.put("/candidates/me",headers=cand["h"],json={"skills":["Python"]}).status_code == 200
    class Broken(type(client.app.state.ai)):
        def match(self, *a, **k):
            raise AIServiceError("AI service request failed: ConnectError")
    client.app.state.ai = Broken(_settings())
    r = client.get("/jobs", headers=cand["h"])
    assert r.status_code == 502 and "AI service" in r.json()["detail"]
