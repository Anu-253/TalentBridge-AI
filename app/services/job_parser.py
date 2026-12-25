
"""Job description skill extraction service."""

from app.services.ai.nlp_engine import extract_skills


def extract_job_skills(description: str) -> list[str]:
    """Extract skills mentioned in a job description."""

    if not description or not description.strip():
        return []

    skills = extract_skills(description)

    return skills
