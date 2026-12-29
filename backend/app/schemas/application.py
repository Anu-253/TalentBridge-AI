from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.enums import ApplicationStatus
from app.schemas.job import JobOut, MatchSummary


class ApplicationCreate(BaseModel):
    jobId: str
    profileOnly: bool = False
    resumeId: Optional[str] = Field(default=None, description="Defaults to your latest resume if you have one")
    coverNote: Optional[str] = Field(default=None, max_length=2000)


class StatusUpdate(BaseModel):
    status: ApplicationStatus


class StageEvent(BaseModel):
    status: ApplicationStatus
    at: datetime


class ApplicationOut(BaseModel):
    history: list[StageEvent] = Field(default_factory=list)
    id: str
    jobId: str
    candidateId: str
    status: ApplicationStatus
    resumeId: Optional[str] = None
    coverNote: Optional[str] = None
    appliedAt: datetime
    updatedAt: datetime
    job: Optional[JobOut] = None


class ApplicantCandidate(BaseModel):
    location: Optional[str] = None
    id: str
    fullName: str
    email: str
    headline: Optional[str] = None
    experienceYears: float = 0
    education: str = ""
    skills: list[str] = []


class ResumeInfo(BaseModel):
    version: int
    updatedAt: datetime
    allSkills: list[str] = []
    recentlyAdded: list[str] = []


class ApplicantEntry(BaseModel):
    resumeId: Optional[str] = None
    """One row of the recruiter's AI-ranked list."""
    rank: Optional[int] = None
    applicationId: str
    status: ApplicationStatus
    appliedAt: datetime
    candidate: ApplicantCandidate
    coverNote: Optional[str] = None
    match: Optional[MatchSummary] = None
    resume: Optional[ResumeInfo] = None


class SkillGapSection(BaseModel):
    requiredHeld: list[str]
    requiredMissing: list[str]
    preferredHeld: list[str]
    preferredMissing: list[str]


class Qualifications(BaseModel):
    education: str
    experienceYears: float
    experienceTarget: int


class GapSuggestion(BaseModel):
    skill: str
    suggestion: str


class SimulationBeforeAfter(BaseModel):
    before: int
    now: int
    delta: int


class ApplicantReport(ApplicantEntry):
    """Recruiter 'View report' dialog."""
    jobId: str
    jobTitle: str
    skillGap: Optional[SkillGapSection] = None
    qualifications: Qualifications
    suggestions: list[GapSuggestion]
    simulation: Optional[SimulationBeforeAfter] = None


class ApplicationListResponse(BaseModel):
    items: list[ApplicationOut]
    total: int


class ApplicantListResponse(BaseModel):
    jobId: str
    jobTitle: str
    total: int
    items: list[ApplicantEntry]
