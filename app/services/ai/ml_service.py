
"""TalentBridge AI - ML Provider.

Implements the five AI features using:
1. Vocabulary-based resume skill extraction.
2. TF-IDF and cosine similarity.
3. Existing project skill normalization.
4. Existing project scoring formula.
5. Existing Pydantic API response contracts.
"""

import re
from typing import Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config.settings import Settings
from app.services.ai.base import AIService

from app.services.ai.types import (
    CandidateProfile,
    JobProfile,
    ParsedResume,
    MatchResult,
    SkillGapResult,
    ReadinessResult,
    SimulationResult,
    Recommendation,
    SkillLevel,
    Suggestion,
)

from app.services.ai.nlp_engine import clean_text, extract_skills
from app.services.scoring import compute_match, readiness_level
from app.services.skills import dedupe_skills, skill_keys


class MLProvider(AIService):
    """Machine-learning provider for TalentBridge AI."""

    provider_name = "tfidf-sklearn"
    ml_connected = True

    def __init__(self, settings: Settings):
        self.settings = settings

    # --------------------------------------------------
    # COMMON HELPER METHODS
    # --------------------------------------------------

    def _get_candidate_skills(
        self, candidate: CandidateProfile
    ) -> list[str]:
        """Combine manually supplied and resume-extracted skills."""

        extracted = extract_skills(candidate.resumeText or "")

        return dedupe_skills(candidate.skills + extracted)

    def _candidate_text(self, candidate: CandidateProfile) -> str:
        """Prepare candidate information for text comparison."""

        parts = [
            candidate.resumeText or "",
            " ".join(candidate.skills),
            " ".join(candidate.education),
        ]

        return clean_text(" ".join(parts))

    def _job_text(self, job: JobProfile) -> str:
        """Prepare job information for text comparison."""

        parts = [
            job.title,
            job.description or "",
            " ".join(job.requiredSkills),
            " ".join(job.preferredSkills),
        ]

        return clean_text(" ".join(parts))

    def _find_partial_matches(
        self,
        candidate_skills: list[str],
        target_skills: list[str],
    ) -> dict[str, list[str]]:
        """
        Identify related skills without treating them as exact matches.

        Example:
        Candidate: React
        Required: React Native

        React Native remains missing, but React is reported
        as a related skill.
        """

        partial_matches = {}

        candidate_key_map = {}

        for skill in candidate_skills:
            for key in skill_keys([skill]):
                candidate_key_map[key] = skill

        for target in target_skills:

            target_keys = skill_keys([target])

            # Do not classify exact matches as partial.
            if target_keys.intersection(candidate_key_map):
                continue

            target_words = {
                word.lower()
                for word in re.findall(r"[a-zA-Z0-9]+", target)
                if len(word) > 2
            }

            # Single-word skills are not classified as partial.
            if len(target_words) < 2:
                continue

            related = []

            for candidate_skill in candidate_skills:

                candidate_words = {
                    word.lower()
                    for word in re.findall(
                        r"[a-zA-Z0-9]+", candidate_skill
                    )
                    if len(word) > 2
                }

                overlap = target_words.intersection(candidate_words)

                if overlap:
                    overlap_ratio = len(overlap) / len(target_words)

                    if overlap_ratio >= 0.5:
                        related.append(candidate_skill)

            if related:
                partial_matches[target] = dedupe_skills(related)

        return partial_matches

    # --------------------------------------------------
    # TF-IDF AND COSINE SIMILARITY
    # --------------------------------------------------

    def calculate_similarity(
        self,
        candidate_text: str,
        job_text: str,
    ) -> float:
        """Calculate TF-IDF cosine similarity as a percentage."""

        candidate_text = clean_text(candidate_text)
        job_text = clean_text(job_text)

        if not candidate_text or not job_text:
            return 0.0

        try:
            vectorizer = TfidfVectorizer(
                stop_words="english",
                ngram_range=(1, 2),
            )

            vectors = vectorizer.fit_transform(
                [candidate_text, job_text]
            )

            similarity = cosine_similarity(
                vectors[0:1],
                vectors[1:2],
            )[0][0]

            return round(float(similarity) * 100, 2)

        except ValueError:
            return 0.0

    # --------------------------------------------------
    # FEATURE 1: RESUME PARSING
    # --------------------------------------------------

    def parse_resume(self, text: str) -> ParsedResume:
        """Extract skills, education, experience and contact details."""

        cleaned = clean_text(text)

        skills = extract_skills(cleaned)

        email_match = re.search(
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
            text,
            re.IGNORECASE,
        )

        phone_match = re.search(
            r"(?<!\w)(?:\+?\d{1,3}[-.\s]?)?\d{10}(?!\w)",
            text,
        )

        experience_years = 0.0

        experience_patterns = [
            r"(\d+(?:\.\d+)?)\+?\s*(?:years|year|yrs|yr)\s+of\s+experience",
            r"experience\s+of\s+(\d+(?:\.\d+)?)\+?\s*(?:years|year|yrs|yr)",
            r"(\d+(?:\.\d+)?)\+?\s*(?:years|year|yrs|yr)\s+experience",
        ]

        for pattern in experience_patterns:
            match = re.search(
                pattern,
                text,
                re.IGNORECASE,
            )

            if match:
                experience_years = float(match.group(1))
                break

        education_keywords = [
            "Bachelor of Engineering",
            "Bachelor of Technology",
            "Bachelor's Degree",
            "Master's Degree",
            "B.Tech",
            "B.E.",
            "BCA",
            "MCA",
            "M.Tech",
            "M.E.",
            "MBA",
            "PhD",
            "Diploma",
            "ITI",
        ]

        education = []

        for qualification in education_keywords:
            if re.search(
                re.escape(qualification),
                text,
                re.IGNORECASE,
            ):
                education.append(qualification)

        return ParsedResume(
            skills=skills,
            education=list(dict.fromkeys(education)),
            experienceYears=experience_years,
            email=email_match.group(0) if email_match else None,
            phone=phone_match.group(0) if phone_match else None,
            wordCount=len(cleaned.split()),
            provider=self.provider_name,
        )

    # --------------------------------------------------
    # FEATURE 2: EXPLAINABLE CANDIDATE MATCHING
    # --------------------------------------------------

    def _match(
        self,
        candidate: CandidateProfile,
        job: JobProfile,
    ) -> MatchResult:
        """Calculate candidate-job compatibility."""

        candidate_skills = self._get_candidate_skills(candidate)

        result = compute_match(
            candidate_skills=candidate_skills,
            experience_years=candidate.experienceYears,
            required=job.requiredSkills,
            preferred=job.preferredSkills,
            experience_min=job.experienceMin,
            settings=self.settings,
            subject=candidate.displayName or "This candidate",
        )

        similarity = self.calculate_similarity(
            self._candidate_text(candidate),
            self._job_text(job),
        )

        partial_matches = self._find_partial_matches(
            candidate_skills,
            result["requiredMissing"] + result["preferredMissing"],
        )

        result["explanation"] += (
            f" TF-IDF text similarity: {similarity}%."
        )

        if partial_matches:
            partial_details = []

            for required_skill, related_skills in partial_matches.items():
                partial_details.append(
                    f"{required_skill} has related skill(s): "
                    f"{', '.join(related_skills)}"
                )

            result["explanation"] += (
                " Partial skill matches: "
                + "; ".join(partial_details)
                + ". These are not counted as complete matches."
            )

        result["provider"] = self.provider_name

        return MatchResult(**result)

    def match(
        self,
        candidate: CandidateProfile,
        job: JobProfile,
    ) -> MatchResult:
        """Public candidate matching method."""

        return self._match(candidate, job)

    # --------------------------------------------------
    # FEATURE 3: SKILL GAP ANALYSIS
    # --------------------------------------------------

    def _recommendations(
        self,
        missing_skills: list[str],
        partial_matches: Optional[dict[str, list[str]]] = None,
    ) -> list[Recommendation]:
        """Generate recommendations for missing and partial skills."""

        recommendations = []
        partial_matches = partial_matches or {}

        for index, skill in enumerate(missing_skills):

            if index < 2:
                priority = "High Priority"
            elif index < 5:
                priority = "Medium Priority"
            else:
                priority = "Low Priority"

            related_skills = partial_matches.get(skill, [])

            if related_skills:
                description = (
                    f"You already have related skill(s): "
                    f"{', '.join(related_skills)}. "
                    f"Build on this knowledge to develop complete "
                    f"{skill} skills. Practise through exercises "
                    f"and create a relevant project."
                )
            else:
                description = (
                    f"Develop your knowledge of {skill}. "
                    "Practise through exercises and build a "
                    "project demonstrating your skills."
                )

            recommendations.append(
                Recommendation(
                    skill=skill,
                    title=f"Improve your {skill} skills",
                    description=description,
                    priority=priority,
                    duration=None,
                    durationIsEstimate=True,
                )
            )

        return recommendations

    def skill_gap(
        self,
        candidate: CandidateProfile,
        job: JobProfile,
    ) -> SkillGapResult:
        """Identify matched, missing and partially matched skills."""

        candidate_skills = self._get_candidate_skills(candidate)
        candidate_keys = skill_keys(candidate_skills)

        required = dedupe_skills(job.requiredSkills)
        preferred = dedupe_skills(job.preferredSkills)

        matched_required = [
            skill for skill in required
            if skill_keys([skill]).intersection(candidate_keys)
        ]

        matched_preferred = [
            skill for skill in preferred
            if skill_keys([skill]).intersection(candidate_keys)
        ]

        missing_required = [
            skill for skill in required
            if not skill_keys([skill]).intersection(candidate_keys)
        ]

        missing_preferred = [
            skill for skill in preferred
            if not skill_keys([skill]).intersection(candidate_keys)
        ]

        # Identify related skills for missing requirements.
        all_missing = dedupe_skills(
            missing_required + missing_preferred
        )

        partial_matches = self._find_partial_matches(
            candidate_skills,
            all_missing,
        )

        matched = dedupe_skills(
            matched_required + matched_preferred
        )

        return SkillGapResult(
            matchedSkills=matched,
            missingRequired=missing_required,
            missingPreferred=missing_preferred,
            recommendations=self._recommendations(
                all_missing,
                partial_matches,
            ),
            provider=self.provider_name,
        )

    # --------------------------------------------------
    # FEATURE 4: CAREER READINESS PREDICTION
    # --------------------------------------------------

    def career_readiness(
        self,
        candidate: CandidateProfile,
        jobs: list[JobProfile],
        target: Optional[JobProfile] = None,
    ) -> ReadinessResult:
        """Calculate career readiness using selected job profiles."""

        if target is not None:
            selected_jobs = [target]
        else:
            selected_jobs = list(jobs)

            top_n = self.settings.readiness_top_n

            if top_n > 0:
                selected_jobs = selected_jobs[:top_n]

        scores = [
            self._match(candidate, job).score
            for job in selected_jobs
        ]

        overall_score = (
            round(sum(scores) / len(scores))
            if scores else 0
        )

        all_required = dedupe_skills([
            skill
            for job in selected_jobs
            for skill in job.requiredSkills
        ])

        candidate_skills = self._get_candidate_skills(candidate)
        candidate_keys = skill_keys(candidate_skills)

        skill_levels = []
        strong_skills = []
        missing_skills = []

        for skill in all_required:

            is_present = bool(
                skill_keys([skill]).intersection(candidate_keys)
            )

            if is_present:
                score = 100
                level = "Strong"
                strong_skills.append(skill)
            else:
                score = 0
                level = "Needs improvement"
                missing_skills.append(skill)

            skill_levels.append(
                SkillLevel(
                    name=skill,
                    level=level,
                    score=score,
                    scoreBasis="skill-presence",
                )
            )

        partial_matches = self._find_partial_matches(
            candidate_skills,
            missing_skills,
        )

        return ReadinessResult(
            overallScore=overall_score,
            level=readiness_level(
                overall_score,
                self.settings,
            ),
            skills=skill_levels,
            strongSkills=strong_skills,
            missingSkills=missing_skills,
            recommendations=self._recommendations(
                missing_skills,
                partial_matches,
            ),
            basedOnJobs=len(selected_jobs),
            targetJobId=target.jobId if target else None,
            provider=self.provider_name,
        )

    # --------------------------------------------------
    # FEATURE 5: RESUME-TO-OPPORTUNITY SIMULATOR
    # --------------------------------------------------

    def simulate(
        self,
        original: CandidateProfile,
        updated: Optional[CandidateProfile],
        job: JobProfile,
    ) -> SimulationResult:
        """Compare original and updated resume compatibility."""

        before = self._match(original, job)

        if updated is None:
            missing = dedupe_skills(
                before.requiredMissing + before.preferredMissing
            )

            return SimulationResult(
                before=before,
                after=None,
                delta=None,
                skillsAdded=[],
                skillsRemoved=[],
                suggestions=[
                    Suggestion(
                        skill=skill,
                        type="add-if-true",
                        text=(
                            f"If you genuinely have experience with "
                            f"{skill}, include a relevant project or "
                            "example in your resume."
                        ),
                    )
                    for skill in missing
                ],
                provider=self.provider_name,
            )

        after = self._match(updated, job)

        original_skills = self._get_candidate_skills(original)
        updated_skills = self._get_candidate_skills(updated)

        original_keys = skill_keys(original_skills)
        updated_keys = skill_keys(updated_skills)

        skills_added = [
            skill for skill in updated_skills
            if skill_keys([skill]).isdisjoint(original_keys)
        ]

        skills_removed = [
            skill for skill in original_skills
            if skill_keys([skill]).isdisjoint(updated_keys)
        ]

        missing_skills = dedupe_skills(
            before.requiredMissing + before.preferredMissing
        )

        suggestions = [
            Suggestion(
                skill=skill,
                type="add-if-true",
                text=(
                    f"If you genuinely have experience with {skill}, "
                    "include a relevant project or example in your resume."
                ),
            )
            for skill in missing_skills
        ]

        return SimulationResult(
            before=before,
            after=after,
            delta=after.score - before.score,
            skillsAdded=skills_added,
            skillsRemoved=skills_removed,
            suggestions=suggestions,
            provider=self.provider_name,
        )
