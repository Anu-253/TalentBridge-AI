from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class CompanyProfile(BaseModel):
    website: Optional[str] = Field(default=None, max_length=300)
    industry: Optional[str] = Field(default=None, max_length=100)
    size: Optional[str] = Field(default=None, max_length=50)
    location: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = Field(default=None, max_length=3000)


class RecruiterUpdate(BaseModel):
    recruiterName: Optional[str] = Field(default=None, min_length=2, max_length=100)
    companyName: Optional[str] = Field(default=None, min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=30)
    company: Optional[CompanyProfile] = None


class RecruiterOut(BaseModel):
    id: str
    userId: str
    recruiterName: str
    companyName: str
    email: str
    phone: Optional[str] = None
    company: CompanyProfile = CompanyProfile()
    createdAt: datetime
    updatedAt: datetime
