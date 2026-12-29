"""Resume-to-Opportunity Simulator."""
import re
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pymongo.database import Database

from app.auth.dependencies import get_candidate
from app.config.database import JOBS, RESUMES, SKILL_REPORTS, get_db
from app.config.settings import Settings, get_settings
from app.routes.deps import get_ai
from app.schemas.simulator import SimulatorResponse, SimulatorRole
from app.services import resume_files
from app.services.ai.base import AIService
from app.services.ai.types import CandidateProfile
from app.services.matching import job_profile
from app.utils.ids import to_oid
from app.utils.timeutil import utcnow

router = APIRouter(prefix="/simulator", tags=["Resume Simulator"])
_STOP = {"developer", "engineer", "intern", "trainee", "junior", "senior", "graduate", "and", "the", "a"}


def _tokens(text: str) -> set[str]:
    return {t for t in re.split(r"[^a-z0-9+#.]+", text.lower()) if t}


def resolve_role(db: Database, role: str) -> Optional[dict]:
    want = _tokens(role)
    distinct = want - _STOP
    best, best_key = None, (0, 0)
    for j in db[JOBS].find({"status": "open"}).sort("createdAt", -1):
        have = _tokens(j["title"] + " " + j.get("category", ""))
        d, a = len(distinct & have), len(want & have)
        if (d or (not distinct and a)) and (d, a) > best_key:
            best, best_key = j, (d, a)
    return best


def _profile_from_file(file: UploadFile, ai: AIService, settings: Settings, name: str) -> CandidateProfile:
    _, ext, data = resume_files.read_and_validate(file, settings.max_upload_bytes)
    text = resume_files.extract_text(ext, data)
    p = ai.parse_resume(text)
    return CandidateProfile(displayName=name, skills=p.skills, experienceYears=p.experienceYears,
                            education=p.education, resumeText=text[:20000])


def _profile_from_resume(r: dict, name: str) -> CandidateProfile:
    p = r["parsed"]
    return CandidateProfile(displayName=name, skills=p["skills"], experienceYears=p.get("experienceYears", 0),
                            education=p.get("education", []), resumeText=r.get("extractedText", "")[:20000])


@router.get("/roles", response_model=list[SimulatorRole],
            summary="Open jobs a candidate can target in the simulator")
def roles(cand: dict = Depends(get_candidate), db: Database = Depends(get_db)):
    return [{"jobId": str(j["_id"]), "title": j["title"], "company": j["company"]}
            for j in db[JOBS].find({"status": "open"}).sort("title", 1).limit(200)]


@router.post("/analyze", response_model=SimulatorResponse,
             summary="Score an original resume (and optionally an improved one) against a target job")
def analyze(
    jobId: Optional[str] = Form(None, description="Target job id (preferred)"),
    targetRole: Optional[str] = Form(None, description="Role title, e.g. 'Java Developer'; resolved to the closest open job"),
    original: Optional[UploadFile] = File(None), improved: Optional[UploadFile] = File(None),
    originalResumeId: Optional[str] = Form(None), improvedResumeId: Optional[str] = Form(None),
    cand: dict = Depends(get_candidate), db: Database = Depends(get_db),
    ai: AIService = Depends(get_ai), settings: Settings = Depends(get_settings),
):
    # --- target job
    if jobId:
        job, resolved = db[JOBS].find_one({"_id": to_oid(jobId, "jobId")}), "jobId"
        if not job:
            raise HTTPException(404, "Target job not found")
    elif targetRole and targetRole.strip():
        job, resolved = resolve_role(db, targetRole), "targetRole"
        if not job:
            raise HTTPException(404, f"No open job matches the role '{targetRole}'. Pick a job from GET /simulator/roles.")
    else:
        raise HTTPException(422, "Provide jobId or targetRole")

    name = "You"

    def own_resume(rid: str) -> dict:
        r = db[RESUMES].find_one({"_id": to_oid(rid, "resumeId"), "candidateId": cand["_id"]})
        if not r:
            raise HTTPException(404, "Resume not found")
        return r

    # --- original
    if original is not None and original.filename:
        orig, orig_src = _profile_from_file(original, ai, settings, name), "upload"
    elif originalResumeId:
        orig, orig_src = _profile_from_resume(own_resume(originalResumeId), name), f"resume:{originalResumeId}"
    else:
        latest = db[RESUMES].find_one({"candidateId": cand["_id"]}, sort=[("version", -1)])
        if latest:
            orig, orig_src = _profile_from_resume(latest, name), "latest-resume"
        else:
            orig = CandidateProfile(displayName=name, skills=cand.get("skills", []),
                                    experienceYears=cand.get("experienceYears", 0))
            orig_src = "profile"
    # --- improved (optional)
    upd, upd_src = None, None
    if improved is not None and improved.filename:
        upd, upd_src = _profile_from_file(improved, ai, settings, name), "upload"
    elif improvedResumeId:
        upd, upd_src = _profile_from_resume(own_resume(improvedResumeId), name), f"resume:{improvedResumeId}"

    result = ai.simulate(orig, upd, job_profile(job))
    db[SKILL_REPORTS].insert_one({
        "candidateId": cand["_id"], "type": "simulation", "targetJobId": job["_id"],
        "score": (result.after or result.before).score,
        "report": {"before": result.before.score, "after": result.after.score if result.after else None,
                   "delta": result.delta}, "provider": result.provider, "createdAt": utcnow(),
    })
    return {"job": {"id": str(job["_id"]), "title": job["title"], "company": job["company"]},
            "resolvedFrom": resolved, "originalSource": orig_src, "improvedSource": upd_src,
            "result": result}
