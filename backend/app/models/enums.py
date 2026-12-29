"""Shared enumerations / literals. Values match the frontend's exact strings."""
from enum import Enum
from typing import Literal


class Role(str, Enum):
    candidate = "candidate"
    recruiter = "recruiter"


class ApplicationStatus(str, Enum):
    applied = "applied"
    reviewing = "reviewing"
    shortlisted = "shortlisted"
    interview = "interview"
    offered = "offered"
    hired = "hired"
    rejected = "rejected"


class JobStatus(str, Enum):
    open = "open"
    closed = "closed"


WorkMode = Literal["On-site", "Hybrid", "Remote"]
Employment = Literal["Full-time", "Part-time", "Internship", "Contract"]
