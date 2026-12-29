from tests.conftest import verified
import jwt as pyjwt
import pytest

from app.config.settings import get_settings
from app.utils.timeutil import utcnow
from datetime import timedelta
from tests.conftest import auth


def test_candidate_register_login_me(client):
    r = verified(client,"/auth/candidate/register", json={
        "fullName": "Anagha K", "email": "Anagha@Example.com", "password": "Passw0rd!", "confirmPassword": "Passw0rd!"})
    assert r.status_code == 201
    body = r.json()
    assert body["tokenType"] == "bearer" and body["accessToken"] and body["expiresIn"] > 0
    assert body["user"]["email"] == "anagha@example.com" and body["user"]["role"] == "candidate"
    r = client.post("/auth/candidate/login", json={"email": "ANAGHA@example.com", "password": "Passw0rd!"})
    assert r.status_code == 200
    me = client.get("/auth/me", headers=auth(r.json()["accessToken"]))
    assert me.status_code == 200 and me.json()["fullName"] == "Anagha K"


def test_recruiter_register_login(client):
    r = verified(client,"/auth/recruiter/register", json={
        "recruiterName": "Rita", "companyName": "Acme", "email": "r@acme.com", "password": "Passw0rd!"})
    assert r.status_code == 201 and r.json()["user"]["companyName"] == "Acme"
    assert client.post("/auth/recruiter/login", json={"email": "r@acme.com", "password": "Passw0rd!"}).status_code == 200


def test_password_is_hashed_in_db(client, db):
    verified(client,"/auth/candidate/register", json={"fullName": "Hash Me", "email": "h@e.com", "password": "Passw0rd!"})
    stored = db.users.find_one({"email": "h@e.com"})
    assert stored["passwordHash"].startswith("$2") and "Passw0rd!" not in stored["passwordHash"]


def test_duplicate_email_is_409_across_roles(client, cand):
    r = client.post("/auth/candidate/register", json={"fullName": "Dup", "email": "CAND@example.com", "password": "Passw0rd!"})
    assert r.status_code == 409
    r = client.post("/auth/recruiter/register", json={"recruiterName": "Dup", "companyName": "X Co", "email": "cand@example.com", "password": "Passw0rd!"})
    assert r.status_code == 409


@pytest.mark.parametrize("payload", [
    {"fullName": "A", "email": "a@b.com", "password": "Passw0rd!"},                      # name too short
    {"fullName": "Ok Name", "email": "not-an-email", "password": "Passw0rd!"},          # bad email
    {"fullName": "Ok Name", "email": "a@b.com", "password": "short"},                   # short password
    {"fullName": "Ok Name", "email": "a@b.com", "password": "Passw0rd!", "confirmPassword": "Different1!"},
    {"fullName": "Ok Name", "email": "a@b.com", "password": "x" * 80},                  # > 72
    {"email": "a@b.com", "password": "Passw0rd!"},                                       # missing name
])
def test_candidate_register_validation(client, payload):
    assert client.post("/auth/candidate/register", json=payload).status_code == 422


def test_failed_register_creates_no_user(client, db):
    client.post("/auth/candidate/register", json={"fullName": "Ok Name", "email": "a@b.com", "password": "Passw0rd!", "confirmPassword": "nope1234"})
    assert db.users.count_documents({}) == 0


def test_login_wrong_password_and_unknown_user_look_identical(client, cand):
    a = client.post("/auth/candidate/login", json={"email": "cand@example.com", "password": "WrongPass1"})
    b = client.post("/auth/candidate/login", json={"email": "nobody@example.com", "password": "WrongPass1"})
    assert a.status_code == b.status_code == 401 and a.json() == b.json()


def test_login_through_wrong_portal_is_403(client, cand, rec):
    r = client.post("/auth/recruiter/login", json={"email": "cand@example.com", "password": "Passw0rd!"})
    assert r.status_code == 403 and "candidate" in r.json()["detail"]
    r = client.post("/auth/candidate/login", json={"email": "rec@example.com", "password": "Passw0rd!"})
    assert r.status_code == 403


def test_swagger_form_login(client, cand):
    r = client.post("/auth/token", data={"username": "cand@example.com", "password": "Passw0rd!"})
    assert r.status_code == 200 and r.json()["token_type"] == "bearer"
    assert client.get("/auth/me", headers=auth(r.json()["access_token"])).status_code == 200
    assert client.post("/auth/token", data={"username": "cand@example.com", "password": "bad"}).status_code == 401


def test_protected_routes_reject_missing_and_garbage_tokens(client):
    for path in ["/auth/me", "/candidates/me", "/recruiters/me", "/jobs", "/applications/me", "/saved-jobs", "/resumes"]:
        assert client.get(path).status_code == 401, path
        assert client.get(path, headers=auth("garbage")).status_code == 401, path


def test_tampered_and_expired_and_wrong_alg_tokens(client, cand):
    s = get_settings()
    good = cand["h"]["Authorization"].split()[1]
    assert client.get("/auth/me", headers=auth(good[:-3] + ("abc" if not good.endswith("abc") else "xyz"))).status_code == 401
    expired = pyjwt.encode({"sub": cand["user"]["id"], "role": "candidate", "exp": utcnow() - timedelta(minutes=1)}, s.jwt_secret, algorithm="HS256")
    assert client.get("/auth/me", headers=auth(expired)).status_code == 401
    other = pyjwt.encode({"sub": cand["user"]["id"], "role": "candidate", "exp": utcnow() + timedelta(hours=1)}, "a-different-secret-key-0123456789abcdef", algorithm="HS256")
    assert client.get("/auth/me", headers=auth(other)).status_code == 401
    unsigned = pyjwt.encode({"sub": cand["user"]["id"]}, None, algorithm="none")
    assert client.get("/auth/me", headers=auth(unsigned)).status_code == 401


def test_token_for_deleted_or_disabled_user(client, db, cand):
    db.users.update_one({"email": "cand@example.com"}, {"$set": {"status": "disabled"}})
    assert client.get("/auth/me", headers=cand["h"]).status_code == 403
    db.users.delete_one({"email": "cand@example.com"})
    assert client.get("/auth/me", headers=cand["h"]).status_code == 401


def test_role_based_access_control(client, cand, rec, job):
    # candidate hitting recruiter-only endpoints
    assert client.get("/recruiters/me", headers=cand["h"]).status_code == 403
    assert client.post("/jobs", json={}, headers=cand["h"]).status_code == 403
    assert client.get(f"/jobs/{job['id']}/applicants", headers=cand["h"]).status_code == 403
    # recruiter hitting candidate-only endpoints
    for path in ["/candidates/me", "/candidates/me/dashboard", "/applications/me", "/saved-jobs", "/resumes"]:
        assert client.get(path, headers=rec["h"]).status_code == 403, path
    assert client.post("/applications", json={"jobId": job["id"]}, headers=rec["h"]).status_code == 403
