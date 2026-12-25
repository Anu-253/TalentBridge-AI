"""Skill normalisation helpers (case-insensitive compare + canonical display)."""
import re

from app.services.skill_vocab import KEY_ONLY_ALIASES, VOCAB

_ws = re.compile(r"\s+")

# lowercase alias -> canonical display name
_CANON: dict[str, str] = {}
for _canon, _aliases in VOCAB.items():
    _CANON[_canon.lower()] = _canon
    for _a in _aliases:
        _CANON[_a.lower()] = _canon
for _a, _canon in KEY_ONLY_ALIASES.items():
    _CANON[_a.lower()] = _canon


def skill_key(skill: str) -> str:
    """Comparison key: case/whitespace-insensitive, alias-aware."""
    k = _ws.sub(" ", skill.strip().lower())
    return _CANON[k].lower() if k in _CANON else k


def display_skill(skill: str) -> str:
    s = _ws.sub(" ", skill.strip())
    return _CANON.get(s.lower(), s)


def dedupe_skills(skills: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for s in skills:
        if not s or not s.strip():
            continue
        k = skill_key(s)
        if k in seen:
            continue
        seen.add(k)
        out.append(display_skill(s))
    return out


def skill_keys(skills: list[str]) -> set[str]:
    return {skill_key(s) for s in skills if s and s.strip()}
