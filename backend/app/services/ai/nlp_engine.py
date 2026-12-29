
"""TalentBridge AI - NLP Engine.

Provides text cleaning and vocabulary-based skill extraction.
Uses the existing project vocabulary and normalization helpers.
"""

import re

from app.services.skill_vocab import VOCAB
from app.services.skills import dedupe_skills


def clean_text(text: str) -> str:
    """Clean extracted resume or job-description text."""

    if not text:
        return ""

    text = text.replace("\x00", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def build_skill_patterns():
    """Build case-insensitive patterns from the project vocabulary."""

    patterns = []

    for canonical, aliases in VOCAB.items():
        terms = [canonical, *aliases]

        for term in terms:
            pattern = re.compile(
                r"(?<![A-Za-z0-9+#.])"
                + re.escape(term)
                + r"(?![A-Za-z0-9+#])",
                re.IGNORECASE,
            )

            patterns.append((canonical, pattern))

    return patterns


SKILL_PATTERNS = build_skill_patterns()


def extract_skills(text: str) -> list[str]:
    """Extract canonical skills from resume or job-description text."""

    cleaned = clean_text(text)

    if not cleaned:
        return []

    found = []

    for canonical, pattern in SKILL_PATTERNS:
        if pattern.search(cleaned):
            found.append(canonical)

    return dedupe_skills(found)

