from typing import Optional

from pydantic import BaseModel

from app.services.ai.types import SimulationResult


class SimJob(BaseModel):
    id: str
    title: str
    company: str


class SimulatorResponse(BaseModel):
    job: SimJob
    resolvedFrom: str  # "jobId" | "targetRole"
    originalSource: str  # "upload" | "resume:<id>" | "latest-resume" | "profile"
    improvedSource: Optional[str] = None
    result: SimulationResult
    notice: str = ("Scores use the same method for both resumes. Suggestions are only valid "
                   "for skills you genuinely have; never add qualifications you do not hold.")


class SimulatorRole(BaseModel):
    jobId: str
    title: str
    company: str
