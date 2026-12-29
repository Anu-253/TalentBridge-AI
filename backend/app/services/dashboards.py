"""Data for the candidate dashboard, career readiness page and recruiter dashboard."""
from datetime import timedelta
from typing import Optional

from pymongo.database import Database

from app.config.database import (
    APPLICATIONS, JOBS, MATCH_RESULTS, RESUMES, SAVED_JOBS, SKILL_REPORTS,
)
from app.config.settings import Settings
from app.services.ai.base import AIService
from app.services.ai.types import ReadinessResult
from app.services.matching import candidate_profile, job_profile
from app.utils.timeutil import utcnow

OPEN_JOB_CAP = 200


def open_jobs(db: Database) -> list[dict]:
    return list(db[JOBS].find({"status": "open"}).sort("createdAt", -1).limit(OPEN_JOB_CAP))


def _progress(db: Database, candidate_id, current: int) -> dict:
    """Change vs stored daily snapshots. None when no snapshot is >= 24h old."""
    cutoff = utcnow() - timedelta(hours=24)
    base = {"candidateId": candidate_id, "type": "readiness"}
    prev = db[SKILL_REPORTS].find_one({**base, "createdAt": {"$lte": cutoff}}, sort=[("createdAt", -1)])
    first = db[SKILL_REPORTS].find_one(base, sort=[("createdAt", 1)])
    first_old = first if first and first["createdAt"] <= cutoff else None
    return {
        "readinessChange": current - prev["score"] if prev else None,
        "profileImprovement": current - first_old["score"] if first_old else None,
    }


def _snapshot_if_due(db: Database, candidate_id, result: ReadinessResult) -> None:
    last = db[SKILL_REPORTS].find_one({"candidateId": candidate_id, "type": "readiness"},
                                      sort=[("createdAt", -1)])
    if last and last["createdAt"] > utcnow() - timedelta(hours=24):
        return
    db[SKILL_REPORTS].insert_one({
        "candidateId": candidate_id, "type": "readiness", "score": result.overallScore,
        "targetJobId": None, "report": result.model_dump(), "provider": result.provider,
        "createdAt": utcnow(),
    })


def candidate_readiness(db: Database, ai: AIService, cand: dict,
                        target_job: Optional[dict] = None) -> dict:
    profile = candidate_profile(cand, display_name="You")
    jobs = open_jobs(db)
    jps = [job_profile(j) for j in jobs]
    if not profile.skills:
        return {"provider": ai.provider_name, "available": False, "basedOnJobs": 0, "skills": [], "recommendations": [], "overallScore": None, "level": "Add skills", "readinessChange": None, "profileImprovement": None}
    result = ai.career_readiness(profile, jps, job_profile(target_job) if target_job else None)
    progress = _progress(db, cand["_id"], result.overallScore)
    if not target_job:
        _snapshot_if_due(db, cand["_id"], result)
    return {**result.model_dump(), **progress}


def candidate_dashboard(db: Database, ai: AIService, cand: dict, settings: Settings) -> dict:
    readiness = candidate_readiness(db, ai, cand)
    profile = candidate_profile(cand, display_name="You")
    matches = [ai.match(profile, job_profile(j)).score for j in open_jobs(db)] if profile.skills else []
    counts = {"applied": 0, "reviewing": 0, "shortlisted": 0, "rejected": 0}
    for a in db[APPLICATIONS].find({"candidateId": cand["_id"]}, {"status": 1}):
        counts[a["status"]] = counts.get(a["status"],0)+1
    skills = readiness["skills"]
    return {
        "candidate": {"id": str(cand["_id"]), "fullName": cand["fullName"]},
        "readiness": {
            "score": readiness["overallScore"], "level": readiness["level"],
            "change": readiness["readinessChange"],
            "profileImprovement": readiness["profileImprovement"],
            "basedOnJobs": readiness["basedOnJobs"],
        },
        "skills": {
            "identified": len(cand.get("skills", [])),
            "strong": sum(1 for s in skills if s["level"] == "Strong"),
            "good": sum(1 for s in skills if s["level"] == "Good"),
            "needsImprovement": sum(1 for s in skills if s["level"] == "Needs improvement"),
            "items": skills,
        },
        "jobMatches": sum(1 for s in matches if s >= settings.level_moderate_min),
        "openJobs": len(matches) if profile.skills else len(open_jobs(db)),
        "recommendedActions": readiness["recommendations"][:3],
        "applications": {"total": sum(counts.values()), **counts},
        "savedJobs": db[SAVED_JOBS].count_documents({"candidateId": cand["_id"]}),
        "hasResume": db[RESUMES].count_documents({"candidateId": cand["_id"]}) > 0,
        "provider": readiness["provider"],
    }


def recruiter_dashboard(db: Database, rec: dict) -> dict:
    from app.services.jobs import job_out

    jobs = list(db[JOBS].find({"recruiterId": rec["_id"]}).sort("createdAt", -1))
    ids = [j["_id"] for j in jobs]
    per_job: dict = {i: {"applied": 0, "reviewing": 0, "shortlisted": 0, "rejected": 0} for i in ids}
    for a in db[APPLICATIONS].find({"jobId": {"$in": ids}}, {"jobId": 1, "status": 1}):
        c = per_job[a["jobId"]]
        c[a["status"]] = c.get(a["status"],0)+1
    top: dict = {}
    for m in db[MATCH_RESULTS].find({"jobId": {"$in": ids}}, {"jobId": 1, "score": 1}):
        top[m["jobId"]] = max(top.get(m["jobId"], 0), m["score"])
    items = []
    for j in jobs:
        c = per_job[j["_id"]]
        d = job_out(j, applicant_count=sum(c.values()))
        d.update({"shortlistedCount": c["shortlisted"], "rejectedCount": c["rejected"],
                  "pendingCount": c["applied"], "topScore": top.get(j["_id"])})
        items.append(d)
    totals = {k: sum(c[k] for c in per_job.values()) for k in ("applied", "reviewing", "shortlisted", "rejected")}
    return {
        "recruiter": {"id": str(rec["_id"]), "recruiterName": rec["recruiterName"],
                      "companyName": rec["companyName"]},
        "stats": {
            "openRoles": sum(1 for j in jobs if j["status"] == "open"),
            "totalJobs": len(jobs), "totalApplicants": sum(sum(c.values()) for c in per_job.values()),
            **{s:sum(c.get(s,0) for c in per_job.values()) for s in ("interview","offered","hired") if any(s in c for c in per_job.values())},
            "pending": totals["applied"], "reviewing": totals["reviewing"], "shortlisted": totals["shortlisted"],
            "rejected": totals["rejected"],
        },
        "jobs": items,
    }
