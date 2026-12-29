"""Protected-route dependencies: current user + role-based access control."""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pymongo.database import Database

from app.auth.security import decode_token
from app.config.database import CANDIDATES, RECRUITERS, USERS, get_db
from app.config.settings import Settings, get_settings
from app.models.enums import Role
from app.utils.ids import to_oid

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")

_UNAUTH = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Could not validate credentials",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Database = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    payload = decode_token(token, settings)
    if not payload or "sub" not in payload:
        raise _UNAUTH
    try:
        user = db[USERS].find_one({"_id": to_oid(payload["sub"])})
    except HTTPException:
        raise _UNAUTH
    if not user or payload.get("ver",0) != user.get("sessionVersion",0):
        raise _UNAUTH
    if user.get("status") != "active":
        raise HTTPException(status_code=403, detail="Account is disabled")
    return user


def require_role(role: Role):
    def checker(user: dict = Depends(get_current_user)) -> dict:
        if user["role"] != role.value:
            raise HTTPException(
                status_code=403, detail=f"This endpoint is for {role.value} accounts only"
            )
        return user
    return checker


require_candidate = require_role(Role.candidate)
require_recruiter = require_role(Role.recruiter)


def get_candidate(user: dict = Depends(require_candidate), db: Database = Depends(get_db)) -> dict:
    cand = db[CANDIDATES].find_one({"userId": user["_id"]})
    if not cand:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    return cand


def get_recruiter(user: dict = Depends(require_recruiter), db: Database = Depends(get_db)) -> dict:
    rec = db[RECRUITERS].find_one({"userId": user["_id"]})
    if not rec:
        raise HTTPException(status_code=404, detail="Recruiter profile not found")
    return rec
