"""Glue between MongoDB documents and the AI service contract."""
from typing import Optional

from pymongo.database import Database

from app.config.database import MATCH_RESULTS
from app.services.ai.base import AIService
from app.services.ai.types import CandidateProfile, JobProfile, MatchResult
from app.utils.timeutil import utcnow


def education_summary(candidate: dict) -> str:
    parts = []
    for e in candidate.get("education", []) or []:
        piece = e.get("degree", "")
        if e.get("field"):
            piece += f" {e['field']}"
        parts.append(piece.strip())
    return ", ".join(p for p in parts if p)


def candidate_profile(c: dict, skills: Optional[list[str]] = None,
                      resume_text: Optional[str] = None,
                      display_name: Optional[str] = None) -> CandidateProfile:
    return CandidateProfile(
        displayName=display_name or c.get("fullName"),
        skills=list(skills if skills is not None else c.get("skills", [])),
        experienceYears=float(c.get("experienceYears", 0) or 0),
        education=[education_summary({"education": [e]}) for e in c.get("education", []) or []],
        resumeText=resume_text,
    )


def job_profile(j: dict) -> JobProfile:
    return JobProfile(
        jobId=str(j["_id"]), title=j["title"],
        requiredSkills=list(j.get("requiredSkills", [])),
        preferredSkills=list(j.get("preferredSkills", [])),
        experienceMin=int(j.get("experienceMin", 0) or 0),
        description=j.get("description"),
    )


def match_summary(m: MatchResult) -> dict:
    d = m.model_dump()
    d["percentage"] = d["score"]
    d["matched"] = d.pop("requiredMatched")
    d["missing"] = d.pop("requiredMissing")
    d["matchedPreferred"] = d.pop("preferredMatched")
    d["missingPreferred"] = d.pop("preferredMissing")
    return d


def persist_match(db: Database, candidate_id, job_id, m: MatchResult,
                  resume_version: Optional[int]) -> None:
    db[MATCH_RESULTS].update_one(
        {"candidateId": candidate_id, "jobId": job_id},
        {"$set": {"score": m.score, "result": m.model_dump(), "resumeVersion": resume_version,
                  "provider": m.provider, "computedAt": utcnow()}},
        upsert=True,
    )
