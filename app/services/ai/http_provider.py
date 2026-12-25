"""HTTP AI provider: calls Member 4's service using the documented contract.

Endpoints (all POST, JSON in/out; see docs/AI_CONTRACT.md):
  {AI_SERVICE_URL}/v1/parse-resume  {text}                     -> ParsedResume
  {AI_SERVICE_URL}/v1/match         {candidate, job}           -> MatchResult
  {AI_SERVICE_URL}/v1/skill-gap     {candidate, job}           -> SkillGapResult
  {AI_SERVICE_URL}/v1/readiness     {candidate, jobs, target}  -> ReadinessResult
  {AI_SERVICE_URL}/v1/simulate      {original, updated, job}   -> SimulationResult
"""
from typing import Optional, Type, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.services.ai.base import AIService, AIServiceError
from app.services.ai.types import (
    CandidateProfile, JobProfile, MatchResult, ParsedResume,
    ReadinessResult, SimulationResult, SkillGapResult,
)

T = TypeVar("T", bound=BaseModel)


class HttpAIService(AIService):
    provider_name = "http"
    ml_connected = True  # only meaningful if the remote service is real ML

    def __init__(self, base_url: str, timeout: float = 30.0,
                 transport: Optional[httpx.BaseTransport] = None):
        if not base_url:
            raise AIServiceError("AI_SERVICE_URL is not configured")
        self._client = httpx.Client(base_url=base_url.rstrip("/"), timeout=timeout,
                                    transport=transport)

    def _post(self, path: str, payload: dict, model: Type[T]) -> T:
        try:
            resp = self._client.post(path, json=payload)
            resp.raise_for_status()
            return model.model_validate(resp.json())
        except httpx.HTTPError as exc:
            raise AIServiceError(f"AI service request failed: {exc.__class__.__name__}") from exc
        except (ValueError, ValidationError) as exc:
            raise AIServiceError("AI service returned an invalid response") from exc

    def parse_resume(self, text: str) -> ParsedResume:
        return self._post("/v1/parse-resume", {"text": text}, ParsedResume)

    def match(self, candidate: CandidateProfile, job: JobProfile) -> MatchResult:
        return self._post("/v1/match", {"candidate": candidate.model_dump(), "job": job.model_dump()}, MatchResult)

    def skill_gap(self, candidate: CandidateProfile, job: JobProfile) -> SkillGapResult:
        return self._post("/v1/skill-gap", {"candidate": candidate.model_dump(), "job": job.model_dump()}, SkillGapResult)

    def career_readiness(self, candidate, jobs, target=None) -> ReadinessResult:
        return self._post("/v1/readiness", {
            "candidate": candidate.model_dump(),
            "jobs": [j.model_dump() for j in jobs],
            "target": target.model_dump() if target else None,
        }, ReadinessResult)

    def simulate(self, original, updated, job) -> SimulationResult:
        return self._post("/v1/simulate", {
            "original": original.model_dump(),
            "updated": updated.model_dump() if updated else None,
            "job": job.model_dump(),
        }, SimulationResult)
