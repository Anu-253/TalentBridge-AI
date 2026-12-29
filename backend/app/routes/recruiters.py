from fastapi import APIRouter, Depends
from pymongo.database import Database

from app.auth.dependencies import get_recruiter
from app.config.database import APPLICATIONS, JOBS, RECRUITERS, USERS, get_db
from app.schemas.recruiter import RecruiterOut, RecruiterUpdate
from app.services import dashboards
from app.services.jobs import job_out
from app.utils.ids import serialize
from app.utils.timeutil import utcnow

router = APIRouter(prefix="/recruiters", tags=["Recruiters"])


@router.get("/me", response_model=RecruiterOut, summary="Get my recruiter / company profile")
def get_profile(rec: dict = Depends(get_recruiter)):
    return serialize(rec)


@router.put("/me", response_model=RecruiterOut,
            summary="Update recruiter / company profile (partial). Renaming the company also updates your jobs.")
def update_profile(payload: RecruiterUpdate, rec: dict = Depends(get_recruiter),
                   db: Database = Depends(get_db)):
    fields = payload.model_dump(exclude_unset=True, exclude_none=True)
    if "company" in fields:  # merge into existing company object instead of replacing it
        merged = {**(rec.get("company") or {}), **fields.pop("company")}
        fields["company"] = merged
    if fields:
        fields["updatedAt"] = utcnow()
        db[RECRUITERS].update_one({"_id": rec["_id"]}, {"$set": fields})
        if "recruiterName" in fields:
            db[USERS].update_one({"_id": rec["userId"]}, {"$set": {"fullName": fields["recruiterName"]}})
        if "companyName" in fields:
            db[JOBS].update_many({"recruiterId": rec["_id"]}, {"$set": {"company": fields["companyName"]}})
    return serialize(db[RECRUITERS].find_one({"_id": rec["_id"]}))


@router.get("/me/dashboard", summary="Recruiter dashboard: stats and per-job applicant counts")
def dashboard(rec: dict = Depends(get_recruiter), db: Database = Depends(get_db)):
    return dashboards.recruiter_dashboard(db, rec)


@router.get("/me/jobs", summary="All jobs I have posted (open and closed) with applicant counts")
def my_jobs(rec: dict = Depends(get_recruiter), db: Database = Depends(get_db)):
    jobs = list(db[JOBS].find({"recruiterId": rec["_id"]}).sort("createdAt", -1))
    counts: dict = {}
    for a in db[APPLICATIONS].find({"jobId": {"$in": [j["_id"] for j in jobs]}}, {"jobId": 1}):
        counts[a["jobId"]] = counts.get(a["jobId"], 0) + 1
    return {"items": [job_out(j, counts.get(j["_id"], 0)) for j in jobs], "total": len(jobs)}
