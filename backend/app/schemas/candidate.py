from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.common import SkillList


class Education(BaseModel):
    degree: str = Field(min_length=1, max_length=120)
    institution: Optional[str] = Field(default=None, max_length=150)
    field: Optional[str] = Field(default=None, max_length=120)
    startYear: Optional[int] = Field(default=None, ge=1950, le=2100)
    endYear: Optional[int] = Field(default=None, ge=1950, le=2100)


class Experience(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    company: Optional[str] = Field(default=None, max_length=150)
    startDate: Optional[str] = Field(default=None, max_length=20)
    endDate: Optional[str] = Field(default=None, max_length=20)
    description: Optional[str] = Field(default=None, max_length=2000)


class Links(BaseModel):
    linkedin: Optional[str] = Field(default=None, max_length=300)
    github: Optional[str] = Field(default=None, max_length=300)
    portfolio: Optional[str] = Field(default=None, max_length=300)


class CandidateUpdate(BaseModel):
    """All fields optional: only the fields you send are changed."""
    fullName: Optional[str] = Field(default=None, min_length=2, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=30)
    location: Optional[str] = Field(default=None, max_length=100)
    headline: Optional[str] = Field(default=None, max_length=120, description="Current role, e.g. 'Frontend Engineer'")
    summary: Optional[str] = Field(default=None, max_length=3000)
    skills: Optional[SkillList] = None
    education: Optional[list[Education]] = Field(default=None, max_length=10)
    experienceYears: Optional[float] = Field(default=None, ge=0, le=60)
    experience: Optional[list[Experience]] = Field(default=None, max_length=20)
    links: Optional[Links] = None


class CandidateOut(BaseModel):
    id: str
    userId: str
    fullName: str
    email: str
    phone: Optional[str] = None
    location: Optional[str] = None
    headline: Optional[str] = None
    summary: Optional[str] = None
    skills: list[str] = []
    education: list[Education] = []
    experienceYears: float = 0
    experience: list[Experience] = []
    links: Links = Links()
    createdAt: datetime
    updatedAt: datetime
