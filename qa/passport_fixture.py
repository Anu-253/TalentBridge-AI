"""Launch a local QA demo with fixed GitHub transport responses only."""

from demo import app
from app.routes import passport
import base64


def github(client, path, end):
    if path == "commits/HEAD":
        return {"sha": "a" * 40, "commit": {"tree": {"sha": "b" * 40}}}
    if path.startswith("git/trees/"):
        return {
            "tree": [
                {
                    "path": p,
                    "type": "blob",
                    "size": 125,
                    "mode": "100644",
                    "sha": "c" * 40,
                }
                for p in ("main.py", "README.md", "queries/views.sql")
            ]
        }
    return {"content": base64.b64encode(b"from fastapi import FastAPI").decode()}


passport.github = github

# Isolated browser tests only. The Docker image excludes this directory.
from demo import settings
from app.auth import signup
from pathlib import Path
import os
if os.getenv("QA_MAILBOX") and settings.environment == "demo":
    settings.smtp_host=settings.smtp_user=settings.smtp_from=settings.smtp_password="fixture"
    def capture(settings,address,code):
        Path(os.environ["QA_MAILBOX"]).write_text(code)
    signup.send_code=capture
