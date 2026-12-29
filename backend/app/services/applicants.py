"""Recruiter-side applicant views: AI-ranked list entries and detailed reports."""
from pymongo.database import Database

from app.config.database import RESUMES
from app.services.ai.base import AIService
from app.services.matching import (
    candidate_profile, education_summary, job_profile, match_summary, persist_match,
)
from app.services.skills import skill_key


def latest_resumes(db: Database, candidate_id, n: int = 2) -> list[dict]:
    return list(db[RESUMES].find({"candidateId": candidate_id}).sort("version", -1).limit(n))


def _resume_block(resumes: list[dict], candidate: dict) -> tuple[dict | None, list[str]]:
    if not resumes:
        return None, []
    latest = resumes[0]
    recent: list[str] = []
    if len(resumes) > 1:
        prev_keys = {skill_key(s) for s in resumes[1]["parsed"]["skills"]}
        recent = [s for s in latest["parsed"]["skills"] if skill_key(s) not in prev_keys]
    block = {
        "version": latest["version"], "updatedAt": latest["uploadedAt"],
        "allSkills": list(candidate.get("skills", [])), "recentlyAdded": recent,
    }
    return block, recent


def build_entry(db: Database, ai: AIService, job: dict, application: dict, cand: dict) -> tuple[dict, list[str]]:
    cand = {**cand, **application.get("profileSnapshot", {})}
    submitted = db[RESUMES].find_one({"_id": application.get("resumeId"), "candidateId": cand["_id"]})
    resumes = list(db[RESUMES].find({"candidateId": cand["_id"],"version":{"$lte": submitted["version"]}}).sort("version",-1).limit(2)) if submitted else ([] if "profileSnapshot" in application else latest_resumes(db,cand["_id"]))
    resume_block, recent = _resume_block(resumes, cand)
    match = ai.match(candidate_profile(cand), job_profile(job)) if cand.get("skills") else None
    if match:
        persist_match(db, cand["_id"], job["_id"], match, resumes[0]["version"] if resumes else None)
    entry = {
        "resumeId": str(application["resumeId"]) if application.get("resumeId") else None, "applicationId": str(application["_id"]), "status": application["status"],
        "appliedAt": application["appliedAt"],
        "candidate": {
            "id": str(cand["_id"]), "fullName": cand["fullName"], "email": cand["email"],
            "location": cand.get("location"), "headline": cand.get("headline"), "experienceYears": cand.get("experienceYears", 0),
            "education": education_summary(cand), "skills": cand.get("skills", []),
        },
        "coverNote": application.get("coverNote"), "match": match_summary(match) if match else None, "resume": resume_block,
    }
    return entry, recent


def build_report(db: Database, ai: AIService, job: dict, application: dict, cand: dict) -> dict:
    entry, recent = build_entry(db, ai, job, application, cand)
    cand = {**cand, **application.get("profileSnapshot", {})}
    recent_keys = {skill_key(s) for s in recent}
    before_skills = [s for s in cand.get("skills", []) if skill_key(s) not in recent_keys]
    jp = job_profile(job)
    if not entry["match"]:
        return {**entry, "jobId": str(job["_id"]), "jobTitle": job["title"], "suggestions": [],
                "qualifications": {"education": entry["candidate"]["education"],
                                   "experienceYears": cand.get("experienceYears", 0),
                                   "experienceTarget": job.get("experienceMin", 0)}}
    now_score = entry["match"]["score"]
    before = ai.match(candidate_profile(cand, skills=before_skills), jp).score if recent else now_score
    gap = ai.skill_gap(candidate_profile(cand), jp)
    m = entry["match"]
    entry.update({
        "jobId": str(job["_id"]), "jobTitle": job["title"],
        "skillGap": {"requiredHeld": m["matched"], "requiredMissing": m["missing"],
                     "preferredHeld": m["matchedPreferred"], "preferredMissing": m["missingPreferred"]},
        "qualifications": {"education": entry["candidate"]["education"],
                           "experienceYears": cand.get("experienceYears", 0),
                           "experienceTarget": job.get("experienceMin", 0)},
        "suggestions": [{"skill": r.skill, "suggestion": r.description}
                        for r in gap.recommendations if r.priority == "High Priority"],
        "simulation": {"before": before, "now": now_score, "delta": now_score - before},
    })
    return entry
