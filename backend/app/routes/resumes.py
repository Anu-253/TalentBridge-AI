from pathlib import Path

from bson import ObjectId
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pymongo.database import Database

from app.auth.dependencies import get_candidate, get_current_user
from app.config.database import APPLICATIONS, CANDIDATES, JOBS, RECRUITERS, RESUMES, get_db
from app.config.settings import Settings, get_settings
from app.models.enums import Role
from app.routes.deps import get_ai
from app.schemas.resume import ResumeDetail, ResumeOut
from app.services import resume_files
from app.services.ai.base import AIService
from app.services.skills import dedupe_skills
from app.utils.ids import serialize, to_oid
from app.utils.timeutil import utcnow

router = APIRouter(prefix="/resumes", tags=["Resumes"])
MAX_STORED_TEXT = 200_000


def _out(doc: dict, detail: bool = False) -> dict:
    d = serialize(doc)
    d["textPreview"] = doc.get("extractedText", "")[:300]
    if not detail:
        d.pop("extractedText", None)
    d.pop("storedName", None)
    return d


@router.post("", response_model=ResumeOut, status_code=201,
             summary="Upload a resume (PDF or DOCX). Extracts text, parses it via the AI service, stores a new version")
def upload_resume(
    file: UploadFile = File(..., description="PDF or DOCX, max size set by MAX_UPLOAD_MB"),
    applyToProfile: bool = Form(True, description="Merge the extracted skills into my profile"),
    cand: dict = Depends(get_candidate), db: Database = Depends(get_db),
    ai: AIService = Depends(get_ai), settings: Settings = Depends(get_settings),
):
    name, ext, data = resume_files.read_and_validate(file, settings.max_upload_bytes)
    text = resume_files.extract_text(ext, data)
    parsed = ai.parse_resume(text)
    last = db[RESUMES].find_one({"candidateId": cand["_id"]}, sort=[("version", -1)])
    db[CANDIDATES].update_one({"_id": cand["_id"]}, {"$max": {"resumeCounter": last["version"] if last else 0}})
    from pymongo import ReturnDocument
    version = db[CANDIDATES].find_one_and_update({"_id": cand["_id"]}, {"$inc": {"resumeCounter": 1}},
        return_document=ReturnDocument.AFTER)["resumeCounter"]
    stored = resume_files.store_file(settings.upload_dir, data, ext)
    now = utcnow()
    doc = {
        "_id": ObjectId(), "candidateId": cand["_id"], "version": version,
        "fileName": name, "fileType": resume_files.ALLOWED[ext], "sizeBytes": len(data),
        "storedName": stored, "extractedText": text[:MAX_STORED_TEXT],
        "parsed": parsed.model_dump(), "uploadedAt": now,
    }
    db[RESUMES].insert_one(doc)
    if applyToProfile:
        update = {"skills": dedupe_skills(list(cand.get("skills", [])) + parsed.skills), "updatedAt": now}
        if not cand.get("experienceYears") and parsed.experienceYears:
            update["experienceYears"] = parsed.experienceYears
        db[CANDIDATES].update_one({"_id": cand["_id"]}, {"$set": update})
    return _out(doc)


@router.get("", response_model=list[ResumeOut], summary="My resumes (newest version first)")
def list_resumes(cand: dict = Depends(get_candidate), db: Database = Depends(get_db)):
    return [_out(r) for r in db[RESUMES].find({"candidateId": cand["_id"]}).sort("version", -1)]


def _authorized_resume(db: Database, user: dict, resume_id: str) -> dict:
    r = db[RESUMES].find_one({"_id": to_oid(resume_id, "resumeId")})
    if not r:
        raise HTTPException(404, "Resume not found")
    if user["role"] == Role.candidate.value:
        cand = db[CANDIDATES].find_one({"userId": user["_id"]})
        if cand and cand["_id"] == r["candidateId"]:
            return r
    else:  # recruiter: only for candidates who applied to one of their jobs
        rec = db[RECRUITERS].find_one({"userId": user["_id"]})
        if rec:
            job_ids = [j["_id"] for j in db[JOBS].find({"recruiterId": rec["_id"]}, {"_id": 1})]
            if db[APPLICATIONS].find_one({"resumeId": r["_id"], "candidateId": r["candidateId"], "jobId": {"$in": job_ids}}):
                return r
    raise HTTPException(404, "Resume not found")


@router.get("/{resume_id}", response_model=ResumeDetail, summary="One resume incl. extracted text")
def get_resume(resume_id: str, user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    return _out(_authorized_resume(db, user, resume_id), detail=True)


@router.get("/{resume_id}/file", summary="Download the original resume file")
def download(resume_id: str, user: dict = Depends(get_current_user), db: Database = Depends(get_db),
             settings: Settings = Depends(get_settings)):
    r = _authorized_resume(db, user, resume_id)
    path = Path(settings.upload_dir) / r["storedName"]
    if not path.is_file():
        raise HTTPException(404, "The stored file is no longer available")
    return FileResponse(path, media_type=r["fileType"], filename=r["fileName"])
