import io
import os
import tempfile

# Set env BEFORE the app/settings are imported. Test-only throwaway values.
os.environ["JWT_SECRET"] = "test-secret-key-for-pytest-only-0123456789abcdef"
os.environ["MONGODB_URI"] = "mongodb://unused-in-tests"
os.environ["UPLOAD_DIR"] = tempfile.mkdtemp(prefix="tb_uploads_")
os.environ["AI_PROVIDER"] = "mock"

import mongomock
import pytest
from fastapi.testclient import TestClient

from app.config.database import init_indexes
from app.factory import create_app


@pytest.fixture()
def db():
    """Real MongoDB if TEST_MONGODB_URI and TB_ALLOW_REAL_TEST_DB=yes are set (a throwaway DB is dropped after), else mongomock."""
    uri = os.environ.get("TEST_MONGODB_URI")
    if uri and os.environ.get("TB_ALLOW_REAL_TEST_DB") == "yes":
        from pymongo import MongoClient
        client = MongoClient(uri, tz_aware=True)
        name = "tb_test_" + os.urandom(4).hex()
        yield client[name]
        client.drop_database(name)
        client.close()
    else:
        yield mongomock.MongoClient(tz_aware=True)["tb_test"]


@pytest.fixture()
def client(db,monkeypatch):
    from app.auth import signup
    from app.config.settings import get_settings
    for name in ("smtp_host","smtp_user","smtp_from","smtp_password"):
        monkeypatch.setattr(get_settings(), name, "test")
    codes={}
    monkeypatch.setattr(signup,"send_code",lambda settings,address,code: codes.update({address:code}))
    app = create_app(db=db)
    with TestClient(app) as c:
        c.codes=codes
        yield c


def verified(client, url, json):
    r=client.post(url,json=json)
    assert r.status_code==202, r.text
    return client.post("/auth/verify-email",json={"challenge":r.json()["challenge"],"code":client.codes[json["email"].lower()]})

def _register(client, kind, **kw):
    r = verified(client,f"/auth/{kind}/register", json=kw)
    assert r.status_code == 201, r.text
    return r.json()


def auth(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def cand(client):
    d = _register(client, "candidate", fullName="Test Candidate", email="cand@example.com",
                  password="Passw0rd!", confirmPassword="Passw0rd!")
    return {"h": auth(d["accessToken"]), "user": d["user"]}


@pytest.fixture()
def cand2(client):
    d = _register(client, "candidate", fullName="Second Candidate", email="cand2@example.com",
                  password="Passw0rd!")
    return {"h": auth(d["accessToken"]), "user": d["user"]}


@pytest.fixture()
def rec(client):
    d = _register(client, "recruiter", recruiterName="Rita Recruiter", companyName="Acme Corp",
                  email="rec@example.com", password="Passw0rd!", confirmPassword="Passw0rd!")
    return {"h": auth(d["accessToken"]), "user": d["user"]}


@pytest.fixture()
def rec2(client):
    d = _register(client, "recruiter", recruiterName="Other Rec", companyName="Globex",
                  email="rec2@example.com", password="Passw0rd!")
    return {"h": auth(d["accessToken"]), "user": d["user"]}


JOB = {
    "title": "Senior Frontend Engineer", "location": "Bengaluru", "workMode": "Hybrid",
    "employment": "Full-time", "category": "Frontend", "experienceMin": 5,
    "salaryMin": 20, "salaryMax": 30,
    "requiredSkills": ["React", "TypeScript", "CSS", "Testing", "REST APIs"],
    "preferredSkills": ["GraphQL", "Accessibility", "Next.js"],
    "description": "Build and ship great user interfaces for our product.",
    "responsibilities": ["Build UI", "Review code"],
}


@pytest.fixture()
def job(client, rec):
    r = client.post("/jobs", json=JOB, headers=rec["h"])
    assert r.status_code == 201, r.text
    return r.json()


def make_pdf(text_lines):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 800
    for line in text_lines:
        c.drawString(50, y, line)
        y -= 18
    c.save()
    return buf.getvalue()
