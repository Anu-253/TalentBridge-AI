from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from app.auth.dependencies import get_candidate, require_candidate
from app.config.database import JOBS, SAVED_JOBS, get_db
from app.routes.deps import get_ai
from app.routes.jobs import candidate_view
from app.services.ai.base import AIService
from app.utils.ids import to_oid
from app.utils.timeutil import utcnow

router = APIRouter(prefix="/saved-jobs", tags=["Saved Jobs"])


@router.post("/{job_id}", status_code=201, summary="Save a job (idempotent)")
def save_job(job_id: str, cand: dict = Depends(get_candidate), db: Database = Depends(get_db)):
    oid = to_oid(job_id, "jobId")
    if not db[JOBS].find_one({"_id": oid, "status": "open"}, {"_id": 1}):
        raise HTTPException(404, "Job not found")
    db[SAVED_JOBS].update_one({"candidateId": cand["_id"], "jobId": oid},
                              {"$setOnInsert": {"savedAt": utcnow()}}, upsert=True)
    return {"jobId": job_id, "saved": True}


@router.delete("/{job_id}", summary="Remove a saved job (idempotent)")
def unsave_job(job_id: str, cand: dict = Depends(get_candidate), db: Database = Depends(get_db)):
    db[SAVED_JOBS].delete_one({"candidateId": cand["_id"], "jobId": to_oid(job_id, "jobId")})
    return {"jobId": job_id, "saved": False}


@router.get("", summary="My saved jobs (with match info), most recently saved first")
def list_saved(user: dict = Depends(require_candidate), cand: dict = Depends(get_candidate),
               db: Database = Depends(get_db), ai: AIService = Depends(get_ai)):
    saved = list(db[SAVED_JOBS].find({"candidateId": cand["_id"]}).sort("savedAt", -1))
    jobs = {j["_id"]: j for j in db[JOBS].find({"_id": {"$in": [s["jobId"] for s in saved]}})}
    docs = [jobs[s["jobId"]] for s in saved if s["jobId"] in jobs]
    return {"items": candidate_view(db, ai, user, docs), "total": len(docs)}
