"""DETERMINISTIC MOCK AI provider.

This is NOT machine learning. It is keyword matching + the provisional scoring
formula, so the backend/frontend can be built and tested end to end until
Member 4's real module is connected. Every response carries
provider="mock-deterministic".
"""
import re
from collections import Counter
from math import ceil
from typing import Optional

from app.config.settings import Settings
from app.services.ai.base import AIService
from app.services.ai.types import (
    CandidateProfile, JobProfile, MatchResult, ParsedResume, ReadinessResult,
    Recommendation, SimulationResult, SkillGapResult, SkillLevel, Suggestion,
)
from app.services.scoring import compute_match, readiness_level, round_half_up
from app.services.skill_vocab import VOCAB
from app.services.skills import dedupe_skills, display_skill, skill_key

PROVIDER = "mock-deterministic"

_PATTERNS: list[tuple[str, re.Pattern]] = []
for _canon, _aliases in VOCAB.items():
    for _term in [_canon, *_aliases]:
        _PATTERNS.append((
            _canon,
            re.compile(r"(?<![A-Za-z0-9+#.])" + re.escape(_term) + r"(?![A-Za-z0-9+#])", re.I),
        ))

_YEARS = re.compile(r"(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)\b", re.I)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE = re.compile(r"(?:\+?\d{1,3}[\s-]?)?\d{10}\b")
_EDU = re.compile(
    r"\b(B\.?\s?Tech|B\.?\s?E\.?|B\.?\s?Sc|BCA|B\.?\s?Des|B\.?\s?A\.?|M\.?\s?Tech|M\.?\s?Sc|MCA|"
    r"M\.?\s?Des|MBA|Ph\.?\s?D|Bachelor[^\n,.]*|Master[^\n,.]*)\b[^\n]{0,60}", re.I)

TIPS = {
    "TypeScript": "Take a typed React project to production",
    "Testing": "Add unit and integration tests to a portfolio repo",
    "Machine Learning": "Complete an applied ML course with a deployed model",
    "Statistics": "Cover hypothesis testing and regression",
    "Pandas": "Build a data-cleaning project",
    "SQL": "Practise window functions and joins",
    "Python": "Build a small data project in Python",
    "React": "Build and ship a React app",
    "REST APIs": "Integrate a public API",
    "UX Research": "Run and document a usability study",
    "Design Systems": "Build a component library in Figma",
    "Prototyping": "Prototype a flow end to end",
    "Figma": "Complete a Figma design project",
    "CSS": "Rebuild a responsive layout from scratch",
    "Data Structures": "Practice arrays, strings, linked lists and problem-solving patterns",
}
_DURATION = {"High Priority": "3 weeks", "Medium Priority": "2 weeks", "Low Priority": "1 week"}
_LEVEL_SCORE = {"Strong": 90, "Good": 70, "Needs improvement": 35}  # Dashboard.jsx bar widths


def _rec(skill: str, priority: str) -> Recommendation:
    return Recommendation(
        skill=skill, title=f"Improve {skill}",
        description=TIPS.get(skill, "Complete a hands-on project that uses this skill"),
        priority=priority, duration=_DURATION[priority], durationIsEstimate=True,
    )


class MockAIService(AIService):
    provider_name = PROVIDER
    ml_connected = False

    def __init__(self, settings: Settings):
        self.settings = settings

    def parse_resume(self, text: str) -> ParsedResume:
        found = dedupe_skills([c for c, p in _PATTERNS if p.search(text)])
        years = [float(m) for m in _YEARS.findall(text)]
        edu = []
        for m in _EDU.finditer(text):
            line = " ".join(m.group(0).split())[:100]
            if line not in edu:
                edu.append(line)
        email = _EMAIL.search(text)
        phone = _PHONE.search(text)
        return ParsedResume(
            skills=found, education=edu[:5],
            experienceYears=min(max(years), 40) if years else 0,
            email=email.group(0) if email else None,
            phone=phone.group(0) if phone else None,
            wordCount=len(text.split()), provider=PROVIDER,
        )

    def match(self, candidate: CandidateProfile, job: JobProfile,
              subject: Optional[str] = None) -> MatchResult:
        subject = subject or candidate.displayName or "This candidate"
        r = compute_match(
            candidate_skills=candidate.skills, experience_years=candidate.experienceYears,
            required=job.requiredSkills, preferred=job.preferredSkills,
            experience_min=job.experienceMin, settings=self.settings, subject=subject,
        )
        return MatchResult(**r, provider=PROVIDER)

    def skill_gap(self, candidate: CandidateProfile, job: JobProfile) -> SkillGapResult:
        m = self.match(candidate, job)
        recs = [_rec(s, "High Priority") for s in m.requiredMissing]
        recs += [_rec(s, "Low Priority") for s in m.preferredMissing]
        return SkillGapResult(
            matchedSkills=m.requiredMatched + m.preferredMatched,
            missingRequired=m.requiredMissing, missingPreferred=m.preferredMissing,
            recommendations=recs, provider=PROVIDER,
        )

    def career_readiness(self, candidate: CandidateProfile, jobs: list[JobProfile],
                         target: Optional[JobProfile] = None) -> ReadinessResult:
        considered = [target] if target else list(jobs)
        scored = [(self.match(candidate, j).score, j) for j in considered]
        if not target:
            scored.sort(key=lambda t: -t[0])
            scored = scored[: self.settings.readiness_top_n]
        considered = [j for _, j in scored]
        overall = round_half_up(sum(s for s, _ in scored) / len(scored)) if scored else 0

        demanded: Counter = Counter()
        display: dict[str, str] = {}
        for j in considered:
            for s in j.requiredSkills:
                demanded[skill_key(s)] += 1
                display.setdefault(skill_key(s), display_skill(s))
        cand_keys = {skill_key(s) for s in candidate.skills}

        skills: list[SkillLevel] = []
        for s in candidate.skills:
            lvl = "Strong" if skill_key(s) in demanded else "Good"
            skills.append(SkillLevel(name=display_skill(s), level=lvl, score=_LEVEL_SCORE[lvl]))
        missing_keys = [k for k, _ in demanded.most_common() if k not in cand_keys]
        for k in missing_keys:
            skills.append(SkillLevel(name=display[k], level="Needs improvement",
                                     score=_LEVEL_SCORE["Needs improvement"]))
        half = max(1, ceil(len(considered) / 2))
        recs = [_rec(display[k], "High Priority" if demanded[k] >= half else "Medium Priority")
                for k in missing_keys[:5]]
        return ReadinessResult(
            overallScore=overall, level=readiness_level(overall, self.settings),
            skills=skills,
            strongSkills=[s.name for s in skills if s.level == "Strong"],
            missingSkills=[display[k] for k in missing_keys],
            recommendations=recs, basedOnJobs=len(considered),
            targetJobId=target.jobId if target else None, provider=PROVIDER,
        )

    def simulate(self, original: CandidateProfile, updated: Optional[CandidateProfile],
                 job: JobProfile) -> SimulationResult:
        before = self.match(original, job, subject="You")
        after = self.match(updated, job, subject="You") if updated else None
        ref = after or before
        sk_o = {skill_key(s) for s in original.skills}
        sk_u = {skill_key(s) for s in updated.skills} if updated else sk_o
        added = [display_skill(s) for s in (updated.skills if updated else []) if skill_key(s) not in sk_o]
        removed = [display_skill(s) for s in original.skills if skill_key(s) not in sk_u] if updated else []
        suggestions = [
            Suggestion(
                skill=s, type="add-if-true",
                text=(f"If you genuinely have experience with {s}, mention it with a concrete project "
                      f"or role where you used it. Do not add skills you do not have."),
            )
            for s in ref.requiredMissing + ref.preferredMissing
        ]
        return SimulationResult(
            before=before, after=after,
            delta=(after.score - before.score) if after else None,
            skillsAdded=added, skillsRemoved=removed, suggestions=suggestions, provider=PROVIDER,
        )
