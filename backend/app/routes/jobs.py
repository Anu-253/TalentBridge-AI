from typing import Literal, Optional

from fastapi import Body, APIRouter, Depends, HTTPException, Query, Response
from pymongo.database import Database

from app.auth.dependencies import get_current_user, get_recruiter
from app.config.database import APPLICATIONS, CANDIDATES, JOBS, MATCH_RESULTS, SAVED_JOBS, get_db
from app.models.enums import Employment, Role, WorkMode
from app.routes.deps import get_ai
from app.schemas.application import ApplicantListResponse, ApplicantReport
from app.schemas.job import JobCreate, JobFilters, JobListResponse, JobOut, JobUpdate, JobWithMatch
from app.services import applicants as applicants_svc
from app.services.ai.base import AIService
from app.services.jobs import apply_display_text, build_job_query, experience_text, job_out, salary_text
from app.services.matching import candidate_profile, job_profile, match_summary
from app.utils.ids import serialize, to_oid
from app.utils.timeutil import utcnow

router = APIRouter(prefix="/jobs", tags=["Jobs"])


def candidate_view(db: Database, ai: AIService, user: dict, docs: list[dict]) -> list[dict]:
    """Serialise jobs; for candidates add match + saved/applied flags."""
    cand = db[CANDIDATES].find_one({"userId": user["_id"]}) if user["role"] == Role.candidate.value else None
    saved: set = set()
    applied: set = set()
    if cand:
        ids = [d["_id"] for d in docs]
        saved = {s["jobId"] for s in db[SAVED_JOBS].find({"candidateId": cand["_id"], "jobId": {"$in": ids}})}
        applied = {a["jobId"] for a in db[APPLICATIONS].find({"candidateId": cand["_id"], "jobId": {"$in": ids}})}
        profile = candidate_profile(cand, display_name="You")
    out = []
    for d in docs:
        item = job_out(d)
        if cand:
            item["match"] = match_summary(ai.match(profile, job_profile(d))) if profile.skills else None
            item["saved"] = d["_id"] in saved
            item["applied"] = d["_id"] in applied
        out.append(item)
    return out


def owned_job(db: Database, job_id: str, rec: dict) -> dict:
    job = db[JOBS].find_one({"_id": to_oid(job_id, "jobId")})
    if not job:
        raise HTTPException(404, "Job not found")
    if job["recruiterId"] != rec["_id"]:
        raise HTTPException(403, "You can only manage your own jobs")
    return job


@router.get("", response_model=JobListResponse,
            summary="Browse/search open jobs. Candidates also get per-job match + saved/applied flags")
def list_jobs(
    q: Optional[str] = Query(None, description="Search title, company, description or skills"),
    category: Optional[str] = None, location: Optional[str] = None,
    workMode: Optional[WorkMode] = None, employment: Optional[Employment] = None,
    maxExperience: Optional[int] = Query(None, ge=0, description="Jobs whose minimum experience is <= this"),
    minSalary: Optional[float] = Query(None, ge=0, description="LPA"),
    savedOnly: bool = False,
    sortBy: Literal["newest", "match", "salary"] = "newest",
    page: int = Query(1, ge=1), pageSize: int = Query(20, ge=1, le=100),
    user: dict = Depends(get_current_user), db: Database = Depends(get_db),
    ai: AIService = Depends(get_ai),
):
    query = build_job_query(q=q, category=category, location=location, work_mode=workMode,
                            employment=employment, max_experience=maxExperience, min_salary=minSalary)
    is_cand = user["role"] == Role.candidate.value
    if savedOnly and is_cand:
        cand = db[CANDIDATES].find_one({"userId": user["_id"]})
        query["_id"] = {"$in": [s["jobId"] for s in db[SAVED_JOBS].find({"candidateId": cand["_id"]})]}
    total = db[JOBS].count_documents(query)
    skip = (page - 1) * pageSize
    if sortBy == "match" and is_cand:
        docs = list(db[JOBS].find(query).sort("createdAt", -1).batch_size(100))
        items = candidate_view(db, ai, user, docs)
        items.sort(key=lambda i: -i["match"]["score"] if i["match"] else 1)
        items = items[skip: skip + pageSize]
    else:
        sort = [("salaryMax", -1), ("salaryMin", -1)] if sortBy == "salary" else [("createdAt", -1)]
        docs = list(db[JOBS].find(query).sort(sort).skip(skip).limit(pageSize))
        items = candidate_view(db, ai, user, docs)
    return {"items": items, "total": total, "page": page, "pageSize": pageSize}


@router.get("/filters", response_model=JobFilters, summary="Dropdown options for the Job Matching filters")
def filters(user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    q = {"status": "open"}
    return {
        "categories": sorted(db[JOBS].distinct("category", q)),
        "locations": sorted(db[JOBS].distinct("location", q)),
        "workModes": ["On-site", "Hybrid", "Remote"],
        "employmentTypes": ["Full-time", "Part-time", "Internship", "Contract"],
    }


@router.post("", response_model=JobOut, status_code=201, summary="Create a job (recruiter)")
def create_job(payload: JobCreate, rec: dict = Depends(get_recruiter), db: Database = Depends(get_db)):
    data = payload.model_dump()
    provided = {k for k in payload.model_fields_set if data.get(k) is not None}
    data["company"] = (data.get("company") or rec["companyName"]).strip()
    now = utcnow()
    doc = {**data, "recruiterId": rec["_id"], "status": "open", "createdAt": now, "updatedAt": now}
    apply_display_text(doc, provided)
    db[JOBS].insert_one(doc)
    return job_out(doc, applicant_count=0)


@router.get("/{job_id}", response_model=JobWithMatch, summary="Job details")
def get_job(job_id: str, user: dict = Depends(get_current_user), db: Database = Depends(get_db),
            ai: AIService = Depends(get_ai)):
    job = db[JOBS].find_one({"_id": to_oid(job_id, "jobId")})
    if not job:
        raise HTTPException(404, "Job not found")
    if job["status"] != "open":  # closed jobs: only the owner or an applicant may see them
        allowed = False
        if user["role"] == Role.recruiter.value:
            rec = db["recruiters"].find_one({"userId": user["_id"]})
            allowed = bool(rec and rec["_id"] == job["recruiterId"])
        else:
            cand = db[CANDIDATES].find_one({"userId": user["_id"]})
            allowed = bool(cand and db[APPLICATIONS].find_one({"candidateId": cand["_id"], "jobId": job["_id"]}))
        if not allowed:
            raise HTTPException(404, "Job not found")
    return candidate_view(db, ai, user, [job])[0]


@router.patch("/{job_id}", response_model=JobOut,
              summary="Update a job (recruiter, own jobs; partial). Set status to 'closed' to stop applications")
def update_job(job_id: str, payload: JobUpdate, rec: dict = Depends(get_recruiter),
               db: Database = Depends(get_db)):
    job = owned_job(db, job_id, rec)
    fields = payload.model_dump(exclude_unset=True, exclude_none=True)
    merged = {**job, **fields}
    if merged.get("experienceMax") is not None and merged["experienceMax"] < merged["experienceMin"]:
        raise HTTPException(422, "experienceMax must be >= experienceMin")
    if (merged.get("salaryMin") is not None and merged.get("salaryMax") is not None
            and merged["salaryMax"] < merged["salaryMin"]):
        raise HTTPException(422, "salaryMax must be >= salaryMin")
    if "status" in fields:
        fields["status"] = fields["status"].value if hasattr(fields["status"], "value") else fields["status"]
    if {"experienceMin", "experienceMax", "experience"} & set(fields) and "experience" not in fields:
        fields["experience"] = experience_text(merged["experienceMin"], merged.get("experienceMax"))
    if {"salaryMin", "salaryMax", "salary"} & set(fields) and "salary" not in fields:
        fields["salary"] = salary_text(merged.get("salaryMin"), merged.get("salaryMax"))
    if fields:
        fields["updatedAt"] = utcnow()
        db[JOBS].update_one({"_id": job["_id"]}, {"$set": fields})
    updated = db[JOBS].find_one({"_id": job["_id"]})
    return job_out(updated, db[APPLICATIONS].count_documents({"jobId": job["_id"]}))


@router.delete("/{job_id}", status_code=204,
               summary="Delete a job. Refused (409) if it has applications unless force=true")
def delete_job(job_id: str, force: bool = False, rec: dict = Depends(get_recruiter),
               db: Database = Depends(get_db)):
    job = owned_job(db, job_id, rec)
    n = db[APPLICATIONS].count_documents({"jobId": job["_id"]})
    if n and not force:
        raise HTTPException(409, f"This job has {n} application(s). Close it instead "
                                 "(PATCH status='closed') or delete with force=true.")
    db[APPLICATIONS].delete_many({"jobId": job["_id"]})
    db[SAVED_JOBS].delete_many({"jobId": job["_id"]})
    db[MATCH_RESULTS].delete_many({"jobId": job["_id"]})
    db[JOBS].delete_one({"_id": job["_id"]})
    return Response(status_code=204)


@router.get("/{job_id}/applicants", response_model=ApplicantListResponse,
            summary="AI-ranked applicants for one of my jobs (best match first)")
def job_applicants(job_id: str, status: Optional[Literal["applied", "reviewing", "shortlisted", "interview", "offered", "hired", "rejected"]] = None,
                   rec: dict = Depends(get_recruiter), db: Database = Depends(get_db),
                   ai: AIService = Depends(get_ai)):
    job = owned_job(db, job_id, rec)
    entries = []
    for app in db[APPLICATIONS].find({"jobId": job["_id"]}):
        cand = db[CANDIDATES].find_one({"_id": app["candidateId"]})
        if cand:
            entries.append(applicants_svc.build_entry(db, ai, job, app, cand)[0])
    entries.sort(key=lambda e: (-e["match"]["score"] if e["match"] else 1, e["appliedAt"]))
    for i, e in enumerate(entries, 1):
        e["rank"] = i if e["match"] else None
    if status:
        entries = [e for e in entries if e["status"] == status]
    return {"jobId": str(job["_id"]), "jobTitle": job["title"], "total": len(entries), "items": entries}


@router.get("/{job_id}/compare", response_model=list[ApplicantReport],
            summary="Side-by-side reports for 2-3 applicants of one of my jobs")
def compare(job_id: str, applicationIds: list[str] = Query(..., description="2 or 3 application ids"),
            rec: dict = Depends(get_recruiter), db: Database = Depends(get_db),
            ai: AIService = Depends(get_ai)):
    if not 2 <= len(applicationIds) <= 3:
        raise HTTPException(422, "Select 2 or 3 applications to compare")
    job = owned_job(db, job_id, rec)
    out = []
    for aid in applicationIds:
        app = db[APPLICATIONS].find_one({"_id": to_oid(aid, "applicationId"), "jobId": job["_id"]})
        if not app:
            raise HTTPException(404, f"Application {aid} not found for this job")
        cand = db[CANDIDATES].find_one({"_id": app["candidateId"]})
        out.append(applicants_svc.build_report(db, ai, job, app, cand))
    return out


@router.post("/tools/extract-skills", summary="Suggest skills for a recruiter to review")
def extract_requirements(description: str = Body(embed=True, min_length=1, max_length=15000),
                         rec: dict = Depends(get_recruiter)):
    from app.services.job_parser import parse_requirements
    required, preferred = parse_requirements(description)
    return {"requiredSkills": required, "preferredSkills": preferred}
