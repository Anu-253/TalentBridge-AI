"""Shared per-peer minute counters. Only trust proxy configuration at the server."""
from datetime import datetime, timezone
from hashlib import sha256
from time import time
from fastapi import Request, HTTPException


def limit(request: Request):
    if request.method != "POST":
        return
    path = request.url.path.rstrip("/")
    if path.startswith("/auth/"):
        mail = path.endswith(("/register", "/forgot-password"))
        group, maximum = ("mail", 12) if mail else ("auth", 30)
    elif path.startswith("/inbox/"):
        group, maximum = "inbox", 30
    elif path.startswith("/agents/"):
        group, maximum = "pip", 45
    else:
        return
    now = int(time())
    peer = request.client.host if request.client else "unknown"
    key = sha256(f"{peer}/{group}/{now // 60}".encode()).hexdigest()
    row = request.app.state.db.request_limits.find_one_and_update(
        {"_id": key}, {"$inc": {"hits": 1}, "$setOnInsert": {
            "expires": datetime.fromtimestamp(now + 120, timezone.utc)}},
        upsert=True, return_document=True)
    if row["hits"] > maximum:
        raise HTTPException(429, "Please wait a minute and try again.",
                            headers={"Retry-After": str(60 - now % 60)})
