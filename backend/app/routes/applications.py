from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.auth.dependencies import get_candidate, get_current_user, get_recruiter
from app.config.database import APPLICATIONS, CANDIDATES, JOBS, RESUMES, get_db
from app.models.enums import Role
from app.routes.deps import get_ai
from app.schemas.application import (
    ApplicantReport, ApplicationCreate, ApplicationListResponse, ApplicationOut, StatusUpdate,
)
from app.services import applicants as applicants_svc
from app.services.ai.base import AIService
from app.services.jobs import job_out
from app.services.matching import candidate_profile, job_profile, persist_match
from app.utils.ids import serialize, to_oid
from app.utils.timeutil import utcnow

router = APIRouter(prefix="/applications", tags=["Applications"])


def legacy_history(app):
    events=[{"status":"applied","at":app["appliedAt"]}]
    if app["status"]!="applied":
        events.append({"status":app["status"],"at":app["updatedAt"]})
    return events


def _out(app: dict, job: dict | None) -> dict:
    d = serialize(app)
    d["history"] = app.get("history") or legacy_history(app)
    d["job"] = job_out(job) if job else None
    return d


@router.post("", response_model=ApplicationOut, status_code=201,
             summary="Apply for a job (candidate). Duplicate applications are rejected with 409")
def apply(payload: ApplicationCreate, cand: dict = Depends(get_candidate),
          db: Database = Depends(get_db), ai: AIService = Depends(get_ai)):
    job = db[JOBS].find_one({"_id": to_oid(payload.jobId, "jobId")})
    if not job:
        raise HTTPException(404, "Job not found")
    if job["status"] != "open":
        raise HTTPException(409, "This job is no longer accepting applications")
    if db[APPLICATIONS].find_one({"candidateId": cand["_id"], "jobId": job["_id"]}):
        raise HTTPException(409, "You have already applied for this job")
    resume = None
    if payload.profileOnly and payload.resumeId:
        raise HTTPException(422, "Choose one application source.")
    if payload.resumeId:
        resume = db[RESUMES].find_one({"_id": to_oid(payload.resumeId, "resumeId"), "candidateId": cand["_id"]})
        if not resume:
            raise HTTPException(404, "Resume not found")
    elif not payload.profileOnly:
        resume = db[RESUMES].find_one({"candidateId": cand["_id"]}, sort=[("version", -1)])
    now = utcnow()
    snapshot = {k:cand[k] for k in ("fullName","email","skills","headline","location","experienceYears","education") if k in cand}
    if resume:
        snapshot.update(skills=resume["parsed"]["skills"], experienceYears=resume["parsed"].get("experienceYears",0))
    if not snapshot.get("skills"):
        raise HTTPException(422, "Add skills to your profile or choose a resume with recognized skills before applying.")
    match = ai.match(candidate_profile(snapshot), job_profile(job))
    doc = {"profileSnapshot": snapshot, "candidateId": cand["_id"], "jobId": job["_id"], "status": "applied",
           "resumeId": resume["_id"] if resume else None, "coverNote": payload.coverNote,
           "appliedAt": now, "updatedAt": now}
    try:
        res = db[APPLICATIONS].insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(409, "You have already applied for this job")
    doc["_id"] = res.inserted_id
    from pymongo.errors import PyMongoError
    try:
        persist_match(db, cand["_id"], job["_id"], match, resume["version"] if resume else None)
    except PyMongoError:
        import logging
        logging.getLogger("talentbridge").warning("Match cache unavailable. Recompute on applicant review.")
    return _out(doc, job)


@router.get("/me", response_model=ApplicationListResponse, summary="My applications with job details")
def my_applications(status: Optional[Literal["applied", "reviewing", "shortlisted", "interview", "offered", "hired", "rejected"]] = None,
                    cand: dict = Depends(get_candidate), db: Database = Depends(get_db)):
    q: dict = {"candidateId": cand["_id"]}
    if status:
        q["status"] = status
    apps = list(db[APPLICATIONS].find(q).sort("appliedAt", -1))
    jobs = {j["_id"]: j for j in db[JOBS].find({"_id": {"$in": [a["jobId"] for a in apps]}})}
    return {"items": [_out(a, jobs.get(a["jobId"])) for a in apps], "total": len(apps)}


def _recruiter_owns(db: Database, user: dict, job: dict) -> bool:
    rec = db["recruiters"].find_one({"userId": user["_id"]})
    return bool(rec and rec["_id"] == job["recruiterId"])


@router.get("/{application_id}", response_model=ApplicationOut,
            summary="One application (the applicant, or the recruiter who owns the job)")
def get_application(application_id: str, user: dict = Depends(get_current_user),
                    db: Database = Depends(get_db)):
    app = db[APPLICATIONS].find_one({"_id": to_oid(application_id, "applicationId")})
    if not app:
        raise HTTPException(404, "Application not found")
    job = db[JOBS].find_one({"_id": app["jobId"]})
    if user["role"] == Role.candidate.value:
        cand = db[CANDIDATES].find_one({"userId": user["_id"]})
        ok = bool(cand and cand["_id"] == app["candidateId"])
    else:
        ok = bool(job and _recruiter_owns(db, user, job))
    if not ok:
        raise HTTPException(404, "Application not found")
    return _out(app, job)


@router.patch("/{application_id}/status", response_model=ApplicationOut,
              summary="Update hiring stage (recruiter who owns the job)")
def update_status(application_id: str, payload: StatusUpdate, rec: dict = Depends(get_recruiter),
                  db: Database = Depends(get_db)):
    app = db[APPLICATIONS].find_one({"_id": to_oid(application_id, "applicationId")})
    job = db[JOBS].find_one({"_id": app["jobId"]}) if app else None
    if not app or not job or job["recruiterId"] != rec["_id"]:
        raise HTTPException(404, "Application not found")
    if app["status"]!=payload.status.value:
        now=utcnow()
        history=app.get("history") or legacy_history(app)
        history.append({"status":payload.status.value,"at":now})
        saved=db[APPLICATIONS].update_one({"_id":app["_id"],"status":app["status"],"updatedAt":app["updatedAt"]},
            {"$set":{"status":payload.status.value,"updatedAt":now,"history":history}})
        if not saved.matched_count:
            raise HTTPException(409,"Application changed. Refresh and retry.")
    return _out(db[APPLICATIONS].find_one({"_id": app["_id"]}), job)


@router.get("/{application_id}/report", response_model=ApplicantReport,
            summary="Detailed applicant report: skill gap, qualifications, simulation, explanation (recruiter)")
def report(application_id: str, rec: dict = Depends(get_recruiter), db: Database = Depends(get_db),
           ai: AIService = Depends(get_ai)):
    app = db[APPLICATIONS].find_one({"_id": to_oid(application_id, "applicationId")})
    job = db[JOBS].find_one({"_id": app["jobId"]}) if app else None
    if not app or not job or job["recruiterId"] != rec["_id"]:
        raise HTTPException(404, "Application not found")
    cand = db[CANDIDATES].find_one({"_id": app["candidateId"]})
    return applicants_svc.build_report(db, ai, job, app, cand)
