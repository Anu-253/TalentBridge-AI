"""Abstract AI service. Member 4's implementation replaces the mock by
implementing this interface (in-process) or by exposing the HTTP contract."""
from abc import ABC, abstractmethod
from typing import Optional

from app.services.ai.types import (
    CandidateProfile, JobProfile, MatchResult, ParsedResume,
    ReadinessResult, SimulationResult, SkillGapResult,
)


class AIServiceError(Exception):
    """Raised when the AI module is unreachable or returns an invalid payload."""


class AIService(ABC):
    provider_name: str = "unknown"
    ml_connected: bool = False

    @abstractmethod
    def parse_resume(self, text: str) -> ParsedResume: ...

    @abstractmethod
    def match(self, candidate: CandidateProfile, job: JobProfile) -> MatchResult: ...

    @abstractmethod
    def skill_gap(self, candidate: CandidateProfile, job: JobProfile) -> SkillGapResult: ...

    @abstractmethod
    def career_readiness(self, candidate: CandidateProfile, jobs: list[JobProfile],
                         target: Optional[JobProfile] = None) -> ReadinessResult: ...

    @abstractmethod
    def simulate(self, original: CandidateProfile, updated: Optional[CandidateProfile],
                 job: JobProfile) -> SimulationResult: ...
