"""Demo data seeder. Loads the SAME sample data the two frontends currently hardcode
(candidate Job Matching jobs + the recruiter portal's jobs/candidates), so the UIs
can be switched to real API data without changing what they show.

    python -m app.scripts.seed --confirm          # uses .env (writes to your Atlas DB!)

Demo accounts (password from SEED_PASSWORD, default shown) are for DEMO ONLY:
    demo.recruiter@example.com / demo.candidate@example.com / <firstname.lastname>@example.com
"""
import argparse
import os
from datetime import datetime, timedelta, timezone

from bson import ObjectId

from app.auth.security import hash_password
from app.config.database import (
    APPLICATIONS, CANDIDATES, JOBS, RECRUITERS, RESUMES, USERS, create_client, init_indexes,
)
from app.config.settings import get_settings
from app.services.jobs import apply_display_text
from app.utils.timeutil import utcnow

DEFAULT_PASSWORD = "Demo@12345"

# ---- candidate-portal sample jobs (JobMatching.jsx) -------------------------------
FRONTEND_JOBS = [
    dict(title="Graduate Software Engineer", company="Example Technology Company", location="Bangalore",
         workMode="Hybrid", employment="Full-time", category="Software Development", experienceMin=0,
         experienceMax=1, salaryMin=5, salaryMax=8, days_ago=2,
         requiredSkills=["Java", "OOP", "SQL", "Data Structures", "Git"], preferredSkills=["Spring Boot", "REST APIs"],
         description="Join the engineering team to develop, maintain and improve enterprise software applications. Work with experienced developers and participate in the complete software development lifecycle.",
         responsibilities=["Develop and maintain software applications.", "Write clean and maintainable code.",
                           "Participate in code reviews and debugging.", "Collaborate with cross-functional engineering teams."]),
    dict(title="Junior Frontend Developer", company="Example Digital Solutions", location="Bangalore",
         workMode="On-site", employment="Full-time", category="Frontend", experienceMin=0, experienceMax=2,
         salaryMin=4, salaryMax=7, days_ago=1,
         requiredSkills=["React", "JavaScript", "HTML", "CSS", "REST APIs"], preferredSkills=["TypeScript", "Next.js"],
         description="Build responsive web applications and interactive user interfaces. Work closely with designers and backend developers to deliver quality digital products.",
         responsibilities=["Develop reusable React components.", "Implement responsive user interfaces.",
                           "Integrate frontend applications with APIs.", "Identify and resolve UI issues."]),
    dict(title="Python Developer Trainee", company="Example Cloud Technologies", location="Hyderabad",
         workMode="Hybrid", employment="Full-time", category="Backend", experienceMin=0, experienceMax=None,
         salaryMin=4, salaryMax=6, days_ago=3,
         requiredSkills=["Python", "SQL", "REST APIs", "Git"], preferredSkills=["Django", "FastAPI"],
         description="Work on backend application development using Python. The role involves API development, database operations and application testing.",
         responsibilities=["Develop Python-based applications.", "Build and integrate REST APIs.",
                           "Work with relational databases.", "Debug and test application functionality."]),
    dict(title="Full Stack Developer Intern", company="Example Product Labs", location="Mysore",
         workMode="On-site", employment="Internship", category="Full Stack", experienceMin=0, experienceMax=None,
         salaryMin=3, salaryMax=5, days_ago=5,
         requiredSkills=["React", "Node.js", "JavaScript", "MongoDB", "REST APIs"], preferredSkills=["Express.js", "AWS"],
         description="Contribute to full-stack application development using modern JavaScript technologies. Work on frontend components, backend services and database integration.",
         responsibilities=["Develop frontend features using React.", "Build backend APIs using Node.js.",
                           "Integrate MongoDB databases.", "Collaborate with the development team."]),
]

# ---- recruiter-portal sample data (public/recruiter/data.js) ---------------------
PORTAL_JOBS = {
    1: dict(title="Senior Frontend Engineer", company="Stripe", location="Bengaluru", workMode="Hybrid", category="Frontend",
            experienceMin=5, requiredSkills=["React", "TypeScript", "CSS", "Testing", "REST APIs"],
            preferredSkills=["GraphQL", "Accessibility", "Next.js"]),
    2: dict(title="Data Scientist", company="Flipkart", location="Bengaluru", workMode="On-site", category="Data Science",
            experienceMin=3, requiredSkills=["Python", "SQL", "Machine Learning", "Statistics", "Pandas"],
            preferredSkills=["PyTorch", "MLOps", "Spark"]),
    3: dict(title="Senior Product Designer", company="Figma", location="India", workMode="Remote", category="Design",
            experienceMin=4, requiredSkills=["Figma", "UX Research", "Prototyping", "Design Systems"],
            preferredSkills=["Accessibility", "HTML/CSS", "Motion"]),
}
# (job, name, current role, years, education, skills, newly-added skills, updated, resume version)
PORTAL_CANDIDATES = [
    (1, "Aarav Mehta", "Frontend Engineer", 6, "B.Tech Computer Science", ["React", "TypeScript", "CSS", "Testing", "REST APIs", "Next.js", "Accessibility"], ["Testing"], "2026-12-01", 4),
    (1, "Priya Nair", "UI Engineer", 4, "B.E. Information Science", ["React", "CSS", "REST APIs", "TypeScript", "GraphQL"], ["TypeScript"], "2026-11-30", 3),
    (1, "Rohan Das", "Web Developer", 7, "BCA, MCA", ["React", "CSS", "REST APIs", "Testing", "GraphQL", "Next.js"], [], "2026-10-12", 2),
    (1, "Sneha Iyer", "Junior Developer", 2, "B.Sc Computer Science", ["React", "CSS", "REST APIs"], ["React"], "2026-12-02", 5),
    (2, "Karthik Rao", "ML Engineer", 4, "M.Tech Data Science", ["Python", "SQL", "Machine Learning", "Statistics", "Pandas", "PyTorch"], ["PyTorch"], "2026-11-28", 3),
    (2, "Ananya Sen", "Data Analyst", 3, "M.Sc Statistics", ["Python", "SQL", "Pandas", "Statistics"], ["Statistics"], "2026-12-01", 6),
    (2, "Vikram Joshi", "Data Engineer", 5, "B.Tech Electronics", ["Python", "Machine Learning", "Spark", "MLOps", "SQL"], [], "2026-09-03", 1),
    (3, "Meera Kapoor", "Product Designer", 5, "B.Des Interaction Design", ["Figma", "UX Research", "Prototyping", "Design Systems", "Accessibility"], ["Design Systems"], "2026-12-02", 4),
    (3, "Dev Malhotra", "Visual Designer", 3, "B.A. Graphic Design", ["Figma", "Prototyping", "HTML/CSS", "Motion"], [], "2026-10-20", 2),
    (3, "Isha Verma", "UX Designer", 4, "M.Des HCI", ["Figma", "UX Research", "Prototyping", "Design Systems", "Motion", "HTML/CSS"], ["Motion"], "2026-11-29", 3),
]
DEMO_CANDIDATE_SKILLS = ["Java", "Python", "React", "JavaScript", "HTML", "CSS", "Node.js", "Express.js",
                         "MySQL", "MongoDB", "Git", "AWS"]


def _ensure_user(db, email, role, full_name, password_hash):
    existing = db[USERS].find_one({"email": email})
    if existing:
        return existing, False
    u = {"_id": ObjectId(), "email": email, "passwordHash": password_hash, "role": role,
         "fullName": full_name, "status": "active", "createdAt": utcnow()}
    db[USERS].insert_one(u)
    return u, True


def seed(db, password: str = DEFAULT_PASSWORD) -> dict:
    """Idempotent: existing accounts/jobs are left untouched."""
    now = utcnow()
    pw = hash_password(password)
    summary = {"users": 0, "jobs": 0, "applications": 0, "resumes": 0}

    ru, created = _ensure_user(db, "demo.recruiter@example.com", "recruiter", "Demo Recruiter", pw)
    summary["users"] += created
    rec = db[RECRUITERS].find_one({"userId": ru["_id"]})
    if not rec:
        rec = {"_id": ObjectId(), "userId": ru["_id"], "recruiterName": "Demo Recruiter",
               "companyName": "TalentBridge Demo Co", "email": ru["email"], "phone": None,
               "company": {}, "createdAt": now, "updatedAt": now}
        db[RECRUITERS].insert_one(rec)

    def ensure_job(spec: dict, days_ago: int = 3) -> dict:
        existing = db[JOBS].find_one({"recruiterId": rec["_id"], "title": spec["title"], "company": spec["company"]})
        if existing:
            return existing
        spec = dict(spec)
        spec.pop("days_ago", None)
        doc = {"employment": "Full-time", "experienceMax": None, "salaryMin": None, "salaryMax": None,
               "preferredSkills": [], "responsibilities": [],
               "description": f"{spec['title']} at {spec['company']} (demo listing).",
               **spec, "recruiterId": rec["_id"], "status": "open",
               "createdAt": now - timedelta(days=days_ago), "updatedAt": now}
        apply_display_text(doc, set())
        db[JOBS].insert_one(doc)
        summary["jobs"] += 1
        return doc

    for spec in FRONTEND_JOBS:
        ensure_job(spec, spec["days_ago"])
    portal_jobs = {k: ensure_job(v, 3) for k, v in PORTAL_JOBS.items()}

    for job_no, name, role, years, edu, skills, new, updated, ver in PORTAL_CANDIDATES:
        email = name.lower().replace(" ", ".") + "@example.com"
        u, created = _ensure_user(db, email, "candidate", name, pw)
        summary["users"] += created
        cand = db[CANDIDATES].find_one({"userId": u["_id"]})
        if not cand:
            cand = {"_id": ObjectId(), "userId": u["_id"], "fullName": name, "email": email, "phone": None,
                    "location": None, "headline": role, "summary": None, "skills": skills,
                    "education": [{"degree": edu}], "experienceYears": years, "experience": [],
                    "links": {}, "createdAt": now, "updatedAt": now}
            db[CANDIDATES].insert_one(cand)
            when = datetime.fromisoformat(updated).replace(tzinfo=timezone.utc)
            versions = [(ver - 1, [s for s in skills if s not in new])] if new else []
            versions.append((ver, skills))
            for v, sk in versions:
                db[RESUMES].insert_one({
                    "candidateId": cand["_id"], "version": v, "fileName": f"{name.replace(' ', '_')}_v{v}.pdf",
                    "fileType": "application/pdf", "sizeBytes": 0, "storedName": "", "extractedText": "",
                    "parsed": {"skills": sk, "education": [edu], "experienceYears": years, "email": email,
                               "phone": None, "wordCount": 0, "provider": "seed"},
                    "uploadedAt": when - timedelta(days=0 if v == ver else 14)})
                summary["resumes"] += 1
        job = portal_jobs[job_no]
        if not db[APPLICATIONS].find_one({"candidateId": cand["_id"], "jobId": job["_id"]}):
            db[APPLICATIONS].insert_one({"candidateId": cand["_id"], "jobId": job["_id"], "status": "applied",
                                         "resumeId": None, "coverNote": None, "appliedAt": now, "updatedAt": now})
            summary["applications"] += 1

    cu, created = _ensure_user(db, "demo.candidate@example.com", "candidate", "Demo Candidate", pw)
    summary["users"] += created
    if not db[CANDIDATES].find_one({"userId": cu["_id"]}):
        db[CANDIDATES].insert_one({
            "userId": cu["_id"], "fullName": "Demo Candidate", "email": cu["email"], "phone": None,
            "location": "Bangalore", "headline": "Fresher", "summary": None, "skills": DEMO_CANDIDATE_SKILLS,
            "education": [{"degree": "B.E.", "field": "Computer Science"}], "experienceYears": 0,
            "experience": [], "links": {}, "createdAt": now, "updatedAt": now})
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed demo data into the configured MongoDB database")
    parser.add_argument("--confirm", action="store_true", help="required: acknowledge this writes demo data")
    args = parser.parse_args()
    if not args.confirm:
        raise SystemExit("Refusing to run without --confirm (this writes demo data to the DB in .env).")
    settings = get_settings()
    client = create_client(settings.mongodb_uri)
    db = client[settings.mongodb_db]
    init_indexes(db)
    print("Seeded:", seed(db, os.environ.get("SEED_PASSWORD", DEFAULT_PASSWORD)))
    client.close()


if __name__ == "__main__":
    main()
