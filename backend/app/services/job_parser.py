"""Classify explicit headings, inline cues and suffixes. Structured jobs take priority."""
import re
from app.services.ai.nlp_engine import extract_skills
from app.services.skills import dedupe_skills, skill_key

OPTIONAL = r"nice[- ]to[- ]have|preferred|optional|desirable|bonus|a plus|not required"
REQUIRED = r"required|mandatory|essential|must[- ]have|requirements?"
CUE = re.compile(rf"\b({OPTIONAL}|{REQUIRED})\b", re.I)

def parse_requirements(text):
    buckets = {True: [], False: []}
    section = False
    for line in re.split(r"[\n;]|\.(?=\s|$)", text):
        line = line.strip(" -*•\t")
        if not line:
            continue
        # Split mixed clauses while preserving lists such as 'Python, SQL required'.
        parts = re.split(rf",\s*(?=(?:{OPTIONAL}|{REQUIRED})\b)|(?<=required),\s*|(?<=preferred),\s*|(?<=required)\s+and\s+|(?<=preferred)\s+and\s+|\s+(?:but|while|whereas)\s+", line, flags=re.I)
        for part in parts:
            cue = CUE.search(part)
            optional = section
            if cue:
                optional = bool(re.fullmatch(OPTIONAL, cue[0], re.I))
                if not extract_skills(part) or ":" in part and not extract_skills(part.split(":")[0]):
                    section = optional
            buckets[optional].extend(extract_skills(part))
    required = dedupe_skills(buckets[False])
    keys = {skill_key(x) for x in required}
    return required, [s for s in dedupe_skills(buckets[True]) if skill_key(s) not in keys]
