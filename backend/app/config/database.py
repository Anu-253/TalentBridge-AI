"""MongoDB Atlas connection management, collection names and indexes."""
from fastapi import Request
from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database

USERS = "users"
CANDIDATES = "candidates"
RECRUITERS = "recruiters"
JOBS = "jobs"
APPLICATIONS = "applications"
RESUMES = "resumes"
MATCH_RESULTS = "match_results"
SKILL_REPORTS = "skill_reports"
SAVED_JOBS = "saved_jobs"


def create_client(uri: str) -> MongoClient:
    if not uri:
        raise RuntimeError(
            "MONGODB_URI is not set. Copy .env.example to .env and add your Atlas URI."
        )
    # tz_aware so datetimes round-trip as UTC-aware values
    return MongoClient(uri, tz_aware=True, serverSelectionTimeoutMS=8000)


def ping(db: Database) -> bool:
    try:
        db.command("ping")
        return True
    except Exception:
        return False


def init_indexes(db: Database) -> None:
    db.request_limits.create_index("expires", expireAfterSeconds=0)
    db.messages.create_index([("thread",1),("_id",-1)])
    """Idempotent. Creates unique constraints and query indexes."""
    db["pending_signups"].create_index("expires", expireAfterSeconds=0)
    db["pending_signups"].create_index("challenge", unique=True)
    db["skill_passports"].create_index([("owner", ASCENDING), ("repo", ASCENDING)], unique=True, name="uq_passport_repo")
    db[USERS].create_index([("email", ASCENDING)], unique=True, name="uq_users_email")
    db[CANDIDATES].create_index([("userId", ASCENDING)], unique=True, name="uq_cand_user")
    db[RECRUITERS].create_index([("userId", ASCENDING)], unique=True, name="uq_rec_user")
    db[JOBS].create_index([("recruiterId", ASCENDING)], name="ix_jobs_recruiter")
    db[JOBS].create_index([("status", ASCENDING), ("createdAt", DESCENDING)], name="ix_jobs_status_created")
    db[JOBS].create_index([("category", ASCENDING)], name="ix_jobs_category")
    db[JOBS].create_index([("location", ASCENDING)], name="ix_jobs_location")
    db[APPLICATIONS].create_index(
        [("candidateId", ASCENDING), ("jobId", ASCENDING)], unique=True, name="uq_app_cand_job"
    )
    db[APPLICATIONS].create_index([("jobId", ASCENDING), ("status", ASCENDING)], name="ix_app_job_status")
    db[RESUMES].create_index(
        [("candidateId", ASCENDING), ("version", DESCENDING)], name="ix_resume_cand_version"
    )
    db[MATCH_RESULTS].create_index(
        [("candidateId", ASCENDING), ("jobId", ASCENDING)], unique=True, name="uq_match_cand_job"
    )
    db[SKILL_REPORTS].create_index(
        [("candidateId", ASCENDING), ("type", ASCENDING), ("createdAt", DESCENDING)],
        name="ix_report_cand_type_created",
    )
    db[SAVED_JOBS].create_index(
        [("candidateId", ASCENDING), ("jobId", ASCENDING)], unique=True, name="uq_saved_cand_job"
    )


def get_db(request: Request) -> Database:
    """FastAPI dependency. The Database lives on app.state (set in create_app)."""
    return request.app.state.db
