"""PROVISIONAL match scoring, configurable via settings.

Default formula (taken from the existing recruiter portal, pending agreement
with Member 4):

    score = 70 * required_matched/required_total
          + 15 * preferred_matched/preferred_total
          + 15 * min(candidate_years / required_min_years, 1)

Rules documented in docs/SCORING.md:
  * A component with nothing to measure (no preferred skills, or no required
    skills) is dropped and the remaining weights are rescaled to total 100.
  * Experience always counts; experienceMin == 0 gives full experience credit.
  * Rounding is half-up (matches JavaScript Math.round used by the portal).
"""
import math

from app.config.settings import Settings
from app.services.skills import skill_key, skill_keys


def round_half_up(x: float) -> int:
    return int(math.floor(x + 0.5))


def match_level(score: int, s: Settings) -> str:
    if score >= s.level_strong_min:
        return "Strong Match"
    if score >= s.level_moderate_min:
        return "Moderate Match"
    return "Needs Improvement"


def readiness_level(score: int, s: Settings) -> str:
    if score >= s.readiness_ready_min:
        return "Ready now"
    if score >= s.readiness_nearly_min:
        return "Nearly ready"
    return "Developing"


def explain(subject: str, m: dict, required_total: int, preferred_total: int,
            years: float, min_years: int) -> str:
    verb = "cover" if subject.lower() == "you" else "covers"
    text = f"{subject} {verb} {len(m['requiredMatched'])} of {required_total} required skills"
    if preferred_total:
        if m["preferredMatched"]:
            text += (f" and {len(m['preferredMatched'])} of {preferred_total} preferred "
                     f"({', '.join(m['preferredMatched'])})")
        else:
            text += " and none of the preferred ones"
    text += ". "
    yrs = int(years) if float(years).is_integer() else years
    if min_years <= 0:
        text += "No minimum experience is required. "
    elif years >= min_years:
        text += f"{yrs} years of experience meets the {min_years}-year bar. "
    else:
        gap = min_years - years
        gap = int(gap) if float(gap).is_integer() else round(gap, 1)
        text += f"{yrs} years is {gap} below the {min_years}-year target. "
    if m["requiredMissing"]:
        text += f"Biggest gap: {', '.join(m['requiredMissing'])}."
    else:
        text += "No required-skill gaps."
    return text


def compute_match(*, candidate_skills: list[str], experience_years: float,
                  required: list[str], preferred: list[str], experience_min: int,
                  settings: Settings, subject: str = "This candidate") -> dict:
    keys = skill_keys(candidate_skills)
    req_matched = [s for s in required if skill_key(s) in keys]
    req_missing = [s for s in required if skill_key(s) not in keys]
    pref_matched = [s for s in preferred if skill_key(s) in keys]
    pref_missing = [s for s in preferred if skill_key(s) not in keys]

    exp_ratio = 1.0 if experience_min <= 0 else min(experience_years / experience_min, 1.0)

    comps: dict[str, tuple[float, float]] = {}  # name -> (weight, ratio)
    if required:
        comps["required"] = (settings.score_weight_required, len(req_matched) / len(required))
    if preferred:
        comps["preferred"] = (settings.score_weight_preferred, len(pref_matched) / len(preferred))
    comps["experience"] = (settings.score_weight_experience, exp_ratio)
    total_w = sum(w for w, _ in comps.values())
    raw = sum((w / total_w) * 100.0 * r for w, r in comps.values())
    score = max(0, min(100, round_half_up(raw)))

    result = {
        "score": score,
        "matchLevel": match_level(score, settings),
        "readinessLevel": readiness_level(score, settings),
        "requiredCoverage": round_half_up(100.0 * len(req_matched) / len(required)) if required else 100,
        "requiredMatched": req_matched,
        "requiredMissing": req_missing,
        "preferredMatched": pref_matched,
        "preferredMissing": pref_missing,
        "experienceMet": experience_min <= 0 or experience_years >= experience_min,
    }
    result["explanation"] = explain(subject, result, len(required), len(preferred),
                                    experience_years, experience_min)
    return result
