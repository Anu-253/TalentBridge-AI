"""Job helpers: display-text generation, serialisation, query building."""
import re
from typing import Optional

from app.schemas.job import JobOut
from app.utils.ids import serialize
from app.utils.timeutil import time_ago


def _num(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else str(x)


def experience_text(emin: int, emax: Optional[int]) -> str:
    if emax is not None:
        return f"{emin}\u2013{emax} years"
    return "Fresher" if emin == 0 else f"{emin}+ years"


def salary_text(smin: Optional[float], smax: Optional[float]) -> Optional[str]:
    if smin is not None and smax is not None:
        return f"{_num(smin)}\u2013{_num(smax)} LPA"
    if smin is not None:
        return f"{_num(smin)}+ LPA"
    if smax is not None:
        return f"Up to {_num(smax)} LPA"
    return None


def apply_display_text(doc: dict, provided: set[str]) -> None:
    """Regenerate `experience`/`salary` unless the caller supplied them explicitly."""
    if "experience" not in provided:
        doc["experience"] = experience_text(doc.get("experienceMin", 0), doc.get("experienceMax"))
    if "salary" not in provided:
        doc["salary"] = salary_text(doc.get("salaryMin"), doc.get("salaryMax"))


def job_out(doc: dict, applicant_count: Optional[int] = None) -> dict:
    d = serialize(doc)
    d["posted"] = time_ago(doc["createdAt"])
    d["applicantCount"] = applicant_count
    return d


def validated_job_out(doc: dict, applicant_count: Optional[int] = None) -> JobOut:
    return JobOut(**job_out(doc, applicant_count))


def escape(text: str) -> str:
    return re.escape(text.strip())


def build_job_query(*, q: Optional[str], category: Optional[str], location: Optional[str],
                    work_mode: Optional[str], employment: Optional[str],
                    max_experience: Optional[int], min_salary: Optional[float]) -> dict:
    query: dict = {"status": "open"}
    ands: list[dict] = []
    if q and q.strip():
        rx = {"$regex": escape(q), "$options": "i"}
        ands.append({"$or": [{"title": rx}, {"company": rx}, {"description": rx},
                             {"requiredSkills": rx}, {"preferredSkills": rx}]})
    if category and category.lower() != "all":
        query["category"] = {"$regex": f"^{escape(category)}$", "$options": "i"}
    if location and location.lower() != "all":
        aliases = {"bengaluru":"Bangalore|Bengaluru", "bangalore":"Bangalore|Bengaluru",
                   "gurgaon":"Gurgaon|Gurugram","gurugram":"Gurgaon|Gurugram",
                   "mysore":"Mysore|Mysuru","mysuru":"Mysore|Mysuru"}
        pattern=aliases.get(location.strip().lower(),escape(location.strip()))
        query["location"] = {"$regex": f"^({pattern})$", "$options": "i"}
    if work_mode and work_mode.lower() != "all":
        query["workMode"] = work_mode
    if employment and employment.lower() != "all":
        query["employment"] = employment
    if max_experience is not None:
        query["experienceMin"] = {"$lte": max_experience}
    if min_salary is not None:
        ands.append({"$or": [{"salaryMax": {"$gte": min_salary}}, {"salaryMin": {"$gte": min_salary}}]})
    if ands:
        query["$and"] = ands
    return query
