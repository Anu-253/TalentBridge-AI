"""Email challenge for new accounts. No live user exists until verification."""
import hmac
import secrets
import smtplib
import ssl
from datetime import timedelta
from email.message import EmailMessage

from fastapi import HTTPException
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

from app.auth.security import hash_password
from app.config.database import USERS
from app.utils.timeutil import utcnow

PENDING = "pending_signups"


class Verification(BaseModel):
    challenge: str = Field(pattern=r"^[a-f0-9]{48}$")
    code: str = Field(pattern=r"^[0-9]{6}$")


def send_code(settings, address, code):
    msg = EmailMessage()
    msg["From"] = settings.smtp_from
    msg["To"] = address
    msg["Subject"] = "Verify your TalentBridge email"
    msg.set_content(f"Your TalentBridge signup code is {code}. It expires in five minutes. "
                    "Do not share it. If you did not sign up, ignore this email.")
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=12) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(msg)


def signature(settings, challenge, code):
    return hmac.digest(settings.jwt_secret.encode(), f"signup:{challenge}:{code}".encode(), "sha256").hex()


def begin(payload, role, db, settings):
    email = payload.email.lower()
    if db[USERS].find_one({"email": email}, {"_id": 1}):
        raise HTTPException(409, "An account with this email already exists")
    if not all((settings.smtp_host, settings.smtp_user, settings.smtp_password, settings.smtp_from)):
        raise HTTPException(503, "Signup email is not configured. Contact the administrator.")
    now = utcnow()
    challenge = secrets.token_hex(24)
    code = f"{secrets.randbelow(1000000):06d}"
    record = dict(challenge=challenge, signature=signature(settings, challenge, code),
                  role=role, passwordHash=hash_password(payload.password),
                  fullName=(payload.fullName if role == "candidate" else payload.recruiterName).strip(),
                  companyName=getattr(payload, "companyName", "").strip(), attempts=0,
                  expires=now + timedelta(minutes=5), resendAt=now + timedelta(seconds=60))
    try:
        db[PENDING].replace_one({"_id": email, "resendAt": {"$lte": now}},
                                {"_id": email, **record}, upsert=True)
    except DuplicateKeyError:
        raise HTTPException(429, "Please wait one minute before requesting another code.")
    try:
        send_code(settings, email, code)
    except Exception:
        db[PENDING].delete_one({"_id": email, "challenge": challenge})
        raise HTTPException(503, "Could not send the code. Check the email address or contact support.") from None
    return {"challenge": challenge, "expiresIn": 300, "resendAfter": 60}


def consume(payload, db, settings):
    query = {"challenge": payload.challenge, "expires": {"$gt": utcnow()}, "attempts": {"$lt": 5}}
    record = db[PENDING].find_one_and_delete({
        **query, "signature": signature(settings, payload.challenge, payload.code)})
    if not record:
        db[PENDING].update_one(query, {"$inc": {"attempts": 1}})
        raise HTTPException(400, "Incorrect, expired or used code. Request a new code after five attempts.")
    return record
