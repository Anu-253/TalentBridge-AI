
"""TalentBridge AI - Member 4 API Server."""

import io

from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel, Field
from pypdf import PdfReader

from app.config.settings import Settings
from app.services.ai.factory import build_ai_service
from app.services.job_parser import extract_job_skills

from app.services.ai.types import (
    CandidateProfile,
    JobProfile,
    ParsedResume,
    MatchResult,
    SkillGapResult,
    ReadinessResult,
    SimulationResult,
)

# NEW: Groq Generative AI service
from app.services.ai.groq_service import (
    GroqCareerAdvisor,
    GroqServiceError,
)


# --------------------------------------------------
# APPLICATION INITIALIZATION
# --------------------------------------------------

app = FastAPI(title="TalentBridge AI | ML Service")

settings = Settings(_env_file=None)
service = build_ai_service(settings)


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class TextInput(BaseModel):
    text: str


class Pair(BaseModel):
    candidate: CandidateProfile
    job: JobProfile


class ReadinessInput(BaseModel):
    candidate: CandidateProfile
    jobs: list[JobProfile]
    target: JobProfile | None = None


class Comparison(BaseModel):
    original: CandidateProfile
    updated: CandidateProfile | None = None
    job: JobProfile


class JobDescriptionInput(BaseModel):
    description: str


class JobMatchingInput(BaseModel):
    candidate: CandidateProfile
    jobId: str
    title: str
    description: str
    preferredSkills: list[str] = Field(default_factory=list)
    experienceMin: int = 0


class CandidateRankingInput(BaseModel):
    job: JobProfile
    candidates: list[CandidateProfile]


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health():
    return {
        "status": "running",
        "provider": service.provider_name,
        "ml_connected": service.ml_connected,
    }


# --------------------------------------------------
# FEATURE 1: RESUME PARSING
# --------------------------------------------------

@app.post("/v1/parse-resume")
def parse_resume(body: TextInput) -> ParsedResume:
    return service.parse_resume(body.text)


# --------------------------------------------------
# FEATURE 1B: PDF RESUME PARSING
# --------------------------------------------------

@app.post("/v1/parse-resume-pdf")
async def parse_resume_pdf(
    file: UploadFile = File(...)
) -> ParsedResume:

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a PDF file.",
        )

    try:
        pdf_bytes = await file.read()

        if not pdf_bytes:
            raise HTTPException(
                status_code=400,
                detail="The uploaded PDF is empty.",
            )

        reader = PdfReader(io.BytesIO(pdf_bytes))

        if reader.is_encrypted:
            raise HTTPException(
                status_code=400,
                detail="Encrypted PDFs are not supported.",
            )

        extracted_pages = []

        for page in reader.pages:
            page_text = page.extract_text()

            if page_text:
                extracted_pages.append(page_text)

        resume_text = "\n".join(extracted_pages).strip()

        if not resume_text:
            raise HTTPException(
                status_code=400,
                detail=(
                    "No readable text found. "
                    "The PDF may be scanned or image-based."
                ),
            )

        return service.parse_resume(resume_text)

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"PDF processing failed: {error}",
        ) from error

    finally:
        await file.close()


# --------------------------------------------------
# JOB DESCRIPTION SKILL EXTRACTION
# --------------------------------------------------

@app.post("/v1/extract-job-skills")
def extract_job_description_skills(
    body: JobDescriptionInput
):
    skills = extract_job_skills(body.description)

    return {
        "skills": skills,
        "count": len(skills),
        "provider": service.provider_name,
    }


# --------------------------------------------------
# AUTOMATED JOB-TO-CANDIDATE MATCHING
# --------------------------------------------------

@app.post("/v1/match-job-description")
def match_job_description(
    body: JobMatchingInput
):

    extracted_skills = extract_job_skills(
        body.description
    )

    job = JobProfile(
        jobId=body.jobId,
        title=body.title,
        requiredSkills=extracted_skills,
        preferredSkills=body.preferredSkills,
        experienceMin=body.experienceMin,
        description=body.description,
    )

    result = service.match(
        body.candidate,
        job,
    )

    return {
        "extractedSkills": extracted_skills,
        "matchResult": result,
    }


# --------------------------------------------------
# FEATURE 2: EXPLAINABLE CANDIDATE MATCHING
# --------------------------------------------------

@app.post("/v1/match")
def match(body: Pair) -> MatchResult:
    return service.match(
        body.candidate,
        body.job,
    )


# --------------------------------------------------
# FEATURE 3: SKILL GAP ANALYSIS
# --------------------------------------------------

@app.post("/v1/skill-gap")
def gap(body: Pair) -> SkillGapResult:
    return service.skill_gap(
        body.candidate,
        body.job,
    )


# --------------------------------------------------
# NEW FEATURE: GENERATIVE AI CAREER ADVISOR (GROQ)
# --------------------------------------------------

@app.post("/v1/career-advice")
def career_advice(body: Pair):

    # Step 1: Calculate candidate-job compatibility
    # using the existing ML engine.

    match_result = service.match(
        body.candidate,
        body.job,
    )

    # Step 2: Identify skill gaps using existing ML logic.

    skill_gap_result = service.skill_gap(
        body.candidate,
        body.job,
    )

    # Step 3: Generate personalized advice using Groq.

    try:
        advisor = GroqCareerAdvisor()

        advice = advisor.generate_advice(
            candidate=body.candidate.model_dump(),
            job=body.job.model_dump(),
            match_result=match_result.model_dump(),
            skill_gap_result=skill_gap_result.model_dump(),
        )

    except GroqServiceError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error),
        ) from error

    # Step 4: Return ML results and Generative AI advice.

    return {
        "candidateName": body.candidate.displayName,
        "jobTitle": body.job.title,
        "matchResult": match_result.model_dump(),
        "skillGap": skill_gap_result.model_dump(),
        "careerAdvice": advice,
        "provider": "groq",
    }


# --------------------------------------------------
# FEATURE 4: CAREER READINESS
# --------------------------------------------------

@app.post("/v1/readiness")
def readiness(body: ReadinessInput) -> ReadinessResult:
    return service.career_readiness(
        body.candidate,
        body.jobs,
        body.target,
    )


# --------------------------------------------------
# FEATURE 5: RESUME-TO-OPPORTUNITY SIMULATOR
# --------------------------------------------------

@app.post("/v1/simulate")
def simulate(body: Comparison) -> SimulationResult:
    return service.simulate(
        body.original,
        body.updated,
        body.job,
    )


# --------------------------------------------------
# FEATURE 6: AI CANDIDATE RANKING
# --------------------------------------------------

@app.post("/v1/rank-candidates")
def rank_candidates(body: CandidateRankingInput):

    if not body.candidates:
        raise HTTPException(
            status_code=400,
            detail="At least one candidate is required.",
        )

    ranked_candidates = []

    for candidate in body.candidates:

        result = service.match(
            candidate,
            body.job,
        )

        ranked_candidates.append({
            "candidateName": candidate.displayName,
            "score": result.score,
            "matchLevel": result.matchLevel,
            "readinessLevel": result.readinessLevel,
            "requiredMatched": result.requiredMatched,
            "requiredMissing": result.requiredMissing,
            "preferredMatched": result.preferredMatched,
            "preferredMissing": result.preferredMissing,
            "experienceMet": result.experienceMet,
            "explanation": result.explanation,
            "provider": result.provider,
        })

    ranked_candidates.sort(
        key=lambda candidate: candidate["score"],
        reverse=True,
    )

    for rank, candidate in enumerate(
        ranked_candidates,
        start=1,
    ):
        candidate["rank"] = rank

    return {
        "jobId": body.job.jobId,
        "jobTitle": body.job.title,
        "totalCandidates": len(ranked_candidates),
        "rankedCandidates": ranked_candidates,
    }
