from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError
from bson import ObjectId

from app.auth.dependencies import get_current_user
from app.auth.security import create_access_token, hash_password, verify_password
from app.config.database import CANDIDATES, RECRUITERS, USERS, get_db
from app.config.settings import Settings, get_settings
from app.models.enums import Role
from app.schemas.auth import (
    CandidateRegister, LoginRequest, RecruiterRegister, SwaggerToken, TokenResponse, UserOut,
)
from app.utils.timeutil import utcnow

router = APIRouter(prefix="/auth", tags=["Authentication"])

_DUMMY_HASH = hash_password("not-a-real-password")


def _user_out(user: dict, db: Database) -> UserOut:
    company = None
    if user["role"] == Role.recruiter.value:
        rec = db[RECRUITERS].find_one({"userId": user["_id"]}, {"companyName": 1})
        company = rec["companyName"] if rec else None
    return UserOut(id=str(user["_id"]), email=user["email"], role=user["role"],
                   fullName=user["fullName"], companyName=company)


def _token_response(user: dict, db: Database, settings: Settings) -> TokenResponse:
    token, ttl = create_access_token(str(user["_id"]), user["role"], settings, user.get("sessionVersion",0))
    return TokenResponse(accessToken=token, expiresIn=ttl, user=_user_out(user, db))


from app.auth import signup


@router.post("/candidate/register", status_code=202)
def register_candidate(payload: CandidateRegister, db=Depends(get_db), settings=Depends(get_settings)):
    return signup.begin(payload, "candidate", db, settings)


@router.post("/recruiter/register", status_code=202)
def register_recruiter(payload: RecruiterRegister, db=Depends(get_db), settings=Depends(get_settings)):
    return signup.begin(payload, "recruiter", db, settings)


@router.post("/verify-email", response_model=TokenResponse, status_code=201)
def verify_email(payload: signup.Verification, db=Depends(get_db), settings=Depends(get_settings)):
    pending = signup.consume(payload, db, settings)
    now = utcnow()
    user = {"_id": ObjectId(), "email": pending["_id"], "passwordHash": pending["passwordHash"],
            "role": pending["role"], "fullName": pending["fullName"], "status": "active",
            "createdAt": now, "emailVerifiedAt": now}
    try:
        db[USERS].insert_one(user)
    except DuplicateKeyError:
        raise HTTPException(409, "An account with this email already exists")
    profile = dict(userId=user["_id"], email=user["email"], phone=None, createdAt=now, updatedAt=now)
    try:
        if user["role"] == "candidate":
            db[CANDIDATES].insert_one(dict(profile, fullName=user["fullName"], location=None,
                headline=None, summary=None, skills=[], education=[], experienceYears=0, experience=[], links={}))
        else:
            db[RECRUITERS].insert_one(dict(profile, recruiterName=user["fullName"],
                companyName=pending["companyName"], company={}))
    except Exception:
        db[USERS].delete_one({"_id": user["_id"]})
        raise
    return _token_response(user, db, settings)


def _authenticate(db: Database, email: str, password: str) -> dict:
    user = db[USERS].find_one({"email": email.lower()})
    ok = verify_password(password, user["passwordHash"] if user else _DUMMY_HASH)
    if not user or not ok:
        raise HTTPException(status_code=401, detail="Invalid email or password",
                            headers={"WWW-Authenticate": "Bearer"})
    if user.get("status") != "active":
        raise HTTPException(status_code=403, detail="Account is disabled")
    return user


def _login(payload: LoginRequest, role: Role, db: Database, settings: Settings) -> TokenResponse:
    user = _authenticate(db, payload.email, payload.password)
    if user["role"] != role.value:
        raise HTTPException(status_code=403,
                            detail=f"This is a {user['role']} account. Please use the {user['role']} login.")
    check_factor(db,settings,user,payload.otp)
    return _token_response(user, db, settings)


@router.post("/candidate/login", response_model=TokenResponse, summary="Candidate login")
def login_candidate(payload: LoginRequest, db: Database = Depends(get_db),
                    settings: Settings = Depends(get_settings)):
    return _login(payload, Role.candidate, db, settings)


@router.post("/recruiter/login", response_model=TokenResponse, summary="Recruiter login")
def login_recruiter(payload: LoginRequest, db: Database = Depends(get_db),
                    settings: Settings = Depends(get_settings)):
    return _login(payload, Role.recruiter, db, settings)


@router.post("/token", response_model=SwaggerToken, summary="OAuth2 form login (powers the Swagger 'Authorize' button)")
def token(form: OAuth2PasswordRequestForm = Depends(), db: Database = Depends(get_db),
          settings: Settings = Depends(get_settings)):
    user = _authenticate(db, form.username, form.password)
    if user.get("factor"): raise HTTPException(403,"Use portal sign-in with MFA")
    tok, _ = create_access_token(str(user["_id"]), user["role"], settings, user.get("sessionVersion",0))
    return SwaggerToken(access_token=tok)


@router.get("/me", response_model=UserOut, summary="Current authenticated user")
def me(user: dict = Depends(get_current_user), db: Database = Depends(get_db)):
    return _user_out(user, db)


import secrets
import hashlib
import smtplib
import ssl
import logging
from email.message import EmailMessage
from datetime import timedelta
from fastapi import BackgroundTasks
from pydantic import BaseModel, EmailStr, Field
from app.schemas.auth import _PasswordMixin


class Recovery(BaseModel):
    email: EmailStr


class Reset(_PasswordMixin):
    code: str = Field(min_length=20,max_length=100)


def digest(code):
    return hashlib.sha256(code.encode()).hexdigest()


def deliver(settings, address, code):
    if settings.environment=="demo":
        print("Temporary demo only. Password reset code for",address,code,flush=True)
        return
    message=EmailMessage()
    message["From"]=settings.smtp_from
    message["To"]=address
    message["Subject"]="TalentBridge password reset"
    message.set_content(f"Enter this code in TalentBridge within 15 minutes:\n\n{code}\n\nIf you did not request this, ignore this message.")
    with smtplib.SMTP(settings.smtp_host,settings.smtp_port,timeout=10) as server:
        server.starttls(context=ssl.create_default_context())
        server.login(settings.smtp_user,settings.smtp_password)
        server.send_message(message)


def issue_code(db,settings,address):
    now=utcnow()
    code=secrets.token_urlsafe(24)
    key=digest(code)
    user=db[USERS].find_one_and_update(
        {"email":address,"status":"active","$or":[{"resetSent":{"$exists":False}},{"resetSent":{"$lt":now-timedelta(minutes=1)}}]},
        {"$set":{"resetSent":now,"resetDigest":key,"resetUntil":now+timedelta(minutes=15)}})
    if user:
        try:
            deliver(settings,user["email"],code)
        except Exception:
            db[USERS].update_one({"resetDigest":key},{"$unset":{"resetDigest":"","resetUntil":"","resetSent":""}})
            logging.getLogger(__name__).error("Password reset delivery failed. Check SMTP settings.")


@router.post("/forgot-password")
def forgot(payload:Recovery,tasks:BackgroundTasks,db=Depends(get_db),settings=Depends(get_settings)):
    demo=settings.environment=="demo"
    if not demo and not all([settings.smtp_host,settings.smtp_user,settings.smtp_password,settings.smtp_from]):
        raise HTTPException(503,"Email recovery is not configured. Contact the administrator.")
    tasks.add_task(issue_code,db,settings,payload.email.lower())
    return {"demo":demo}


@router.post("/reset-password")
def reset(payload:Reset,db=Depends(get_db)):
    query={"resetDigest":digest(payload.code.strip()),"resetUntil":{"$gt":utcnow()},"status":"active"}
    invalid=HTTPException(400,"Invalid or expired code. Request another code.")
    if not db[USERS].find_one(query,{"_id":1}):
        raise invalid
    hashed=hash_password(payload.password)
    query["resetUntil"]={"$gt":utcnow()}
    result=db[USERS].update_one(query,{"$set":{"passwordHash":hashed},"$inc":{"sessionVersion":1},
        "$unset":{"resetDigest":"","resetUntil":"","pendingFactor":"","pendingUntil":""}})
    if not result.modified_count:
        raise invalid
    return {"ok":True}

import base64
import time
import hmac
import pyotp
from cryptography.fernet import Fernet

def vault(settings):
    key = hmac.digest(settings.jwt_secret.encode(), b"talentbridge/totp/v1", "sha256")
    return Fernet(base64.urlsafe_b64encode(key))

def reserve(db,user):
    # Atomic five-attempt window, shared across setup and login.
    now=utcnow()
    db[USERS].update_one({"_id":user["_id"],"$or":[{"attemptUntil":{"$exists":False}},
        {"attemptUntil":{"$lte":now}}]}, {"$set":{"attempts":0,"attemptUntil":now+timedelta(minutes=5)}})
    if not db[USERS].update_one({"_id":user["_id"],"attempts":{"$lt":5}},
                                  {"$inc":{"attempts":1}}).modified_count:
        raise HTTPException(429,"Too many codes. Try again in five minutes.")

def check_factor(db,settings,user,code):
    if not user.get("factor"): return
    if not code: raise HTTPException(403,"Authenticator code required")
    reserve(db,user)
    query={"_id":user["_id"],"factor":user["factor"]}
    step=int(time.time())//30
    if len(code)==6 and code.isascii() and code.isdigit() and pyotp.TOTP(
        vault(settings).decrypt(user["factor"]).decode()).verify(code,for_time=step*30):
        query["lastStep"]={"$lt":step}
        update={"$set":{"lastStep":step}}
    else:
        query["backupDigest"]=digest(code)
        update={"$unset":{"backupDigest":"","factor":"","lastStep":""},"$inc":{"sessionVersion":1}}
    update.setdefault("$unset",{}).update({"attempts":"","attemptUntil":""})
    if not db[USERS].update_one(query,update).modified_count:
        raise HTTPException(403,"Invalid or used code. Try the next code.")
    if "backupDigest" in query: user["sessionVersion"]=user.get("sessionVersion",0)+1

class Setup(BaseModel):
    password:str=Field(min_length=1,max_length=200)
    code:str=Field(default="",max_length=6)

@router.get("/mfa")
def status(user=Depends(get_current_user)):
    return {"enabled":bool(user.get("factor"))}

@router.post("/mfa")
def setup(payload:Setup,user=Depends(get_current_user),db=Depends(get_db),settings=Depends(get_settings)):
    if user.get("factor"): raise HTTPException(409,"Already enabled")
    reserve(db,user)
    if not verify_password(payload.password,user["passwordHash"]):
        raise HTTPException(403,"Check your password.")
    query={"_id":user["_id"],"passwordHash":user["passwordHash"],"factor":{"$exists":False}}
    if not payload.code:
        secret=pyotp.random_base32()
        if not db[USERS].update_one(query,{"$set":{"pendingFactor":vault(settings).encrypt(secret.encode()),
            "pendingUntil":utcnow()+timedelta(minutes=10)}}).modified_count:
            raise HTTPException(409,"Sign in again")
        return {"secret":secret}
    pending=user.get("pendingFactor")
    step=int(time.time())//30
    if not pending or not payload.code.isascii() or not pyotp.TOTP(vault(settings).decrypt(pending).decode()).verify(payload.code,for_time=step*30):
        raise HTTPException(400,"Check the six-digit code.")
    backup=secrets.token_hex(16)
    query.update(pendingFactor=pending,pendingUntil={"$gt":utcnow()})
    change={"$set":{"factor":pending,"lastStep":step,"backupDigest":digest(backup)},
            "$inc":{"sessionVersion":1},"$unset":{"pendingFactor":"","pendingUntil":"","attempts":"","attemptUntil":""}}
    if not db[USERS].update_one(query,change).modified_count:
        raise HTTPException(409,"Setup expired. Start again.")
    return {"backup":backup}
