from typing import Annotated, Optional

from pydantic import AfterValidator, BaseModel

from app.services.skills import dedupe_skills


def _clean_skills(v: list[str]) -> list[str]:
    if len(v) > 60:
        raise ValueError("A maximum of 60 skills is allowed")
    for s in v:
        if len(s.strip()) > 60:
            raise ValueError("Each skill must be 60 characters or fewer")
    return dedupe_skills(v)


SkillList = Annotated[list[str], AfterValidator(_clean_skills)]


class Message(BaseModel):
    detail: str


class Page(BaseModel):
    total: int
    page: int
    pageSize: int
