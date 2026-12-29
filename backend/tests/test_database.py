import pytest
from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.config.database import APPLICATIONS, SAVED_JOBS, USERS, init_indexes, ping
from app.scripts.seed import seed


def test_indexes_enforce_uniqueness(db):
    init_indexes(db); init_indexes(db)                                  # idempotent
    db[USERS].insert_one({"email": "a@b.com"})
    with pytest.raises(DuplicateKeyError):
        db[USERS].insert_one({"email": "a@b.com"})
    c, j = ObjectId(), ObjectId()
    for coll in (APPLICATIONS, SAVED_JOBS):
        db[coll].insert_one({"candidateId": c, "jobId": j})
        with pytest.raises(DuplicateKeyError):
            db[coll].insert_one({"candidateId": c, "jobId": j})


def test_ping(db):
    assert ping(db) is True


def test_health_endpoint(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["database"] == "connected"
    assert client.get("/").json()["docs"] == "/docs"


def test_health_reports_503_when_db_down(client, monkeypatch):
    import app.routes.system as system
    monkeypatch.setattr(system, "ping", lambda db: False)
    assert client.get("/health").status_code == 503


def test_ids_are_strings_in_every_response(client, cand, rec, job):
    assert client.put("/candidates/me",headers=cand["h"],json={"skills":["Python"]}).status_code == 200
    a = client.post("/applications", json={"jobId": job["id"]}, headers=cand["h"]).json()
    for v in (job["id"], job["recruiterId"], a["id"], a["jobId"], a["candidateId"]):
        assert isinstance(v, str) and len(v) == 24 and ObjectId.is_valid(v)
    assert "_id" not in a and "_id" not in job


def test_seed_is_idempotent(db):
    first = seed(db)
    second = seed(db)
    assert first["jobs"] == 7 and first["users"] == 12 and first["applications"] == 10
    assert second == {"users": 0, "jobs": 0, "applications": 0, "resumes": 0}


def test_cors_and_openapi(client):
    r = client.options("/jobs", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5173"
    bad = client.options("/jobs", headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in bad.headers
    assert client.get("/docs").status_code == 200 and client.get("/openapi.json").json()["info"]["title"]


def test_unhandled_error_does_not_leak_details(db):
    from fastapi.testclient import TestClient
    from app.factory import create_app
    app = create_app(db=db)
    @app.get("/boom")
    def boom():
        raise ValueError("secret internal detail")
    with TestClient(app, raise_server_exceptions=False) as c:
        r = c.get("/boom")
    assert r.status_code == 500 and r.json() == {"detail": "Internal server error"}
