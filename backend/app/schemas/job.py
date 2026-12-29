"""CANONICAL JOB SCHEMA.

One schema serving both portals. Mapping from the existing UIs:

  candidate JobMatching.jsx            recruiter portal data.js     canonical
  -----------------------------------  ---------------------------  ------------------
  id / title / company / location      id / t / co / loc            id/title/company/location
  workMode ("Hybrid"/"On-site")        (inside loc "Bengaluru · Hybrid")  workMode
  experience ("0-1 years")             min (years, int)             experience + experienceMin/Max
  salary ("5-8 LPA")                   -                            salary + salaryMin/Max
  employment / category / posted       -                            employment/category/posted
  requiredSkills / preferredSkills     req / nice                   requiredSkills/preferredSkills
  description / responsibilities       -                            description/responsibilities
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, model_validator

from app.models.enums import Employment, JobStatus, WorkMode
from app.schemas.common import Page, SkillList


class JobBase(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    company: Optional[str] = Field(default=None, max_length=150, description="Defaults to the recruiter's company")
    location: str = Field(min_length=2, max_length=100)
    workMode: WorkMode = "On-site"
    employment: Employment = "Full-time"
    category: str = Field(default="General", min_length=1, max_length=60)
    experienceMin: int = Field(default=0, ge=0, le=50, description="Minimum years (used for scoring)")
    experienceMax: Optional[int] = Field(default=None, ge=0, le=60)
    experience: Optional[str] = Field(default=None, max_length=40, description="Display text; generated if omitted")
    salaryMin: Optional[float] = Field(default=None, ge=0, description="LPA")
    salaryMax: Optional[float] = Field(default=None, ge=0, description="LPA")
    salary: Optional[str] = Field(default=None, max_length=40, description="Display text; generated if omitted")
    requiredSkills: SkillList = Field(min_length=1)
    preferredSkills: SkillList = []
    description: str = Field(min_length=10, max_length=10000)
    responsibilities: list[str] = Field(default=[], max_length=30)

    @model_validator(mode="after")
    def _ranges(self):
        if self.experienceMax is not None and self.experienceMax < self.experienceMin:
            raise ValueError("experienceMax must be >= experienceMin")
        if (self.salaryMin is not None and self.salaryMax is not None
                and self.salaryMax < self.salaryMin):
            raise ValueError("salaryMax must be >= salaryMin")
        return self


class JobCreate(JobBase):
    pass


class JobUpdate(BaseModel):
    """Partial update; only sent fields change."""
    title: Optional[str] = Field(default=None, min_length=3, max_length=150)
    company: Optional[str] = Field(default=None, max_length=150)
    location: Optional[str] = Field(default=None, min_length=2, max_length=100)
    workMode: Optional[WorkMode] = None
    employment: Optional[Employment] = None
    category: Optional[str] = Field(default=None, min_length=1, max_length=60)
    experienceMin: Optional[int] = Field(default=None, ge=0, le=50)
    experienceMax: Optional[int] = Field(default=None, ge=0, le=60)
    experience: Optional[str] = Field(default=None, max_length=40)
    salaryMin: Optional[float] = Field(default=None, ge=0)
    salaryMax: Optional[float] = Field(default=None, ge=0)
    salary: Optional[str] = Field(default=None, max_length=40)
    requiredSkills: Optional[SkillList] = Field(default=None, min_length=1)
    preferredSkills: Optional[SkillList] = None
    description: Optional[str] = Field(default=None, min_length=10, max_length=10000)
    responsibilities: Optional[list[str]] = Field(default=None, max_length=30)
    status: Optional[JobStatus] = None


class MatchSummary(BaseModel):
    score: int
    percentage: int = Field(description="Alias of score (frontend's existing field name)")
    matchLevel: str
    readinessLevel: str
    requiredCoverage: int
    matched: list[str] = Field(description="Required skills the candidate has")
    missing: list[str] = Field(description="Required skills the candidate lacks")
    matchedPreferred: list[str]
    missingPreferred: list[str]
    experienceMet: bool
    explanation: str
    provider: str


class JobOut(BaseModel):
    id: str
    recruiterId: str
    title: str
    company: str
    location: str
    workMode: str
    employment: str
    category: str
    experience: Optional[str] = None
    experienceMin: int = 0
    experienceMax: Optional[int] = None
    salary: Optional[str] = None
    salaryMin: Optional[float] = None
    salaryMax: Optional[float] = None
    requiredSkills: list[str]
    preferredSkills: list[str] = []
    description: str
    responsibilities: list[str] = []
    status: JobStatus
    posted: str
    createdAt: datetime
    updatedAt: datetime
    applicantCount: Optional[int] = None


class JobWithMatch(JobOut):
    """Job as seen by a candidate: includes their match + saved/applied flags."""
    match: Optional[MatchSummary] = None
    saved: bool = False
    applied: bool = False


class JobListResponse(Page):
    items: list[JobWithMatch]


class JobFilters(BaseModel):
    categories: list[str]
    locations: list[str]
    workModes: list[str]
    employmentTypes: list[str]
