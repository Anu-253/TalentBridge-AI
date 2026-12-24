"""AI/ML integration contract (request/response payloads).

These models ARE the contract between the backend and Member 4's module.
They are plain JSON-serialisable pydantic models; see docs/AI_CONTRACT.md.
"""
from typing import Optional

from pydantic import BaseModel, Field


class CandidateProfile(BaseModel):
    displayName: Optional[str] = None  # used as the subject of explanations ('You', 'Aarav Mehta')
    skills: list[str] = []
    experienceYears: float = 0
    education: list[str] = []
    resumeText: Optional[str] = None


class JobProfile(BaseModel):
    jobId: Optional[str] = None
    title: str = ""
    requiredSkills: list[str] = []
    preferredSkills: list[str] = []
    experienceMin: int = 0
    description: Optional[str] = None


class ParsedResume(BaseModel):
    skills: list[str] = []
    education: list[str] = []
    experienceYears: float = 0
    email: Optional[str] = None
    phone: Optional[str] = None
    wordCount: int = 0
    provider: str = ""


class MatchResult(BaseModel):
    score: int = Field(ge=0, le=100)
    matchLevel: str
    readinessLevel: str
    requiredCoverage: int
    requiredMatched: list[str]
    requiredMissing: list[str]
    preferredMatched: list[str]
    preferredMissing: list[str]
    experienceMet: bool
    explanation: str
    provider: str = ""


class Recommendation(BaseModel):
    skill: str
    title: str
    description: str
    priority: str  # "High Priority" | "Medium Priority" | "Low Priority"
    duration: Optional[str] = None
    durationIsEstimate: bool = True


class SkillGapResult(BaseModel):
    matchedSkills: list[str]
    missingRequired: list[str]
    missingPreferred: list[str]
    recommendations: list[Recommendation]
    provider: str = ""


class SkillLevel(BaseModel):
    name: str
    level: str  # "Strong" | "Good" | "Needs improvement"
    score: int
    scoreBasis: str = "level-mapped"


class ReadinessResult(BaseModel):
    overallScore: int
    level: str
    skills: list[SkillLevel]
    strongSkills: list[str]
    missingSkills: list[str]
    recommendations: list[Recommendation]
    basedOnJobs: int
    targetJobId: Optional[str] = None
    provider: str = ""


class Suggestion(BaseModel):
    skill: str
    type: str  # "add-if-true"
    text: str


class SimulationResult(BaseModel):
    before: MatchResult
    after: Optional[MatchResult] = None
    delta: Optional[int] = None
    skillsAdded: list[str] = []
    skillsRemoved: list[str] = []
    suggestions: list[Suggestion] = []
    provider: str = ""
