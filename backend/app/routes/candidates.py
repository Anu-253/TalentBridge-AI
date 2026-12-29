from typing import Optional

from fastapi import Body, APIRouter, Depends, HTTPException
from pymongo.database import Database

from app.auth.dependencies import get_candidate
from app.config.database import CANDIDATES, JOBS, USERS, get_db
from app.config.settings import Settings, get_settings
from app.routes.deps import get_ai
from app.schemas.candidate import CandidateOut, CandidateUpdate
from app.services import dashboards
from app.services.ai.base import AIService
from app.utils.ids import serialize, to_oid
from app.utils.timeutil import utcnow

router = APIRouter(prefix="/candidates", tags=["Candidates"])


@router.get("/me", response_model=CandidateOut, summary="Get my candidate profile")
def get_profile(cand: dict = Depends(get_candidate)):
    return serialize(cand)


@router.put("/me", response_model=CandidateOut,
            summary="Update my profile (partial: only the fields you send change)")
def update_profile(payload: CandidateUpdate, cand: dict = Depends(get_candidate),
                   db: Database = Depends(get_db)):
    fields = payload.model_dump(exclude_unset=True, exclude_none=True)
    if fields:
        fields["updatedAt"] = utcnow()
        db[CANDIDATES].update_one({"_id": cand["_id"]}, {"$set": fields})
        if "fullName" in fields:
            db[USERS].update_one({"_id": cand["userId"]}, {"$set": {"fullName": fields["fullName"]}})
    return serialize(db[CANDIDATES].find_one({"_id": cand["_id"]}))


@router.get("/me/dashboard", summary="Candidate dashboard data (readiness, skills, job matches, applications)")
def dashboard(cand: dict = Depends(get_candidate), db: Database = Depends(get_db),
              ai: AIService = Depends(get_ai), settings: Settings = Depends(get_settings)):
    return dashboards.candidate_dashboard(db, ai, cand, settings)


@router.get("/me/readiness",
            summary="Career readiness report: overall score, per-skill levels, gaps and recommendations")
def readiness(targetJobId: Optional[str] = None, cand: dict = Depends(get_candidate),
              db: Database = Depends(get_db), ai: AIService = Depends(get_ai)):
    target = None
    if targetJobId:
        target = db[JOBS].find_one({"_id": to_oid(targetJobId, "targetJobId")})
        if not target:
            raise HTTPException(404, "Target job not found")
    return dashboards.candidate_readiness(db, ai, cand, target)


@router.post("/me/career-advice/{job_id}", summary="Opt in to Groq advice for one open job")
def career_advice(job_id: str, consent: bool = False,
                  cand: dict = Depends(get_candidate), db: Database = Depends(get_db),
                  ai: AIService = Depends(get_ai), settings: Settings = Depends(get_settings)):
    from app.services.ai.groq_service import advice, AdviceUnavailable
    from app.services.matching import candidate_profile, job_profile
    if not consent:
        raise HTTPException(400, "Set consent=true to send skill labels and score to Groq.")
    job = db[JOBS].find_one({"_id": to_oid(job_id, "jobId"), "status": "open"})
    if not job:
        raise HTTPException(404, "Open job not found")
    match = ai.match(candidate_profile(cand), job_profile(job))
    try:
        return {"advice": advice(settings, match), "provider": "groq"}
    except AdviceUnavailable:
        raise HTTPException(503, "Career advice disabled or unavailable.") from None


@router.post("/me/match-description", summary="Preview a description against my own profile")
def match_description(description: str = Body(embed=True, min_length=1, max_length=15000),
                      cand: dict = Depends(get_candidate), ai: AIService = Depends(get_ai)):
    from app.services.ai.types import JobProfile
    from app.services.job_parser import parse_requirements
    from app.services.matching import candidate_profile
    required, preferred = parse_requirements(description)
    if not required and not preferred:
        raise HTTPException(422, "No known skills found. Include explicit skill requirements.")
    job = JobProfile(requiredSkills=required, preferredSkills=preferred)
    return {"requiredSkills": required, "preferredSkills": preferred,
            "matchResult": ai.match(candidate_profile(cand), job)}
