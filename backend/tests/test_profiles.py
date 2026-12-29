from tests.conftest import auth


def test_candidate_profile_created_on_register_and_updated(client, cand):
    p = client.get("/candidates/me", headers=cand["h"]).json()
    assert p["fullName"] == "Test Candidate" and p["skills"] == [] and p["email"] == "cand@example.com"
    r = client.put("/candidates/me", headers=cand["h"], json={
        "phone": "9999999999", "location": "Bengaluru", "headline": "Frontend Engineer",
        "skills": ["reactjs", "React", "Python", " python "], "experienceYears": 2.5,
        "education": [{"degree": "B.Tech", "field": "Computer Science", "institution": "RVCE", "endYear": 2025}],
        "experience": [{"title": "Intern", "company": "Acme", "description": "Built UI"}],
        "links": {"github": "https://github.com/x"}})
    assert r.status_code == 200
    b = r.json()
    assert b["skills"] == ["React", "Python"]                 # normalised + de-duplicated
    assert b["education"][0]["degree"] == "B.Tech" and b["experienceYears"] == 2.5
    assert b["links"]["github"] == "https://github.com/x" and b["fullName"] == "Test Candidate"
    # partial update leaves other fields alone
    b2 = client.put("/candidates/me", headers=cand["h"], json={"location": "Mysore"}).json()
    assert b2["location"] == "Mysore" and b2["skills"] == ["React", "Python"]


def test_candidate_name_change_syncs_to_user(client, cand):
    client.put("/candidates/me", headers=cand["h"], json={"fullName": "New Name"})
    assert client.get("/auth/me", headers=cand["h"]).json()["fullName"] == "New Name"


def test_candidate_profile_validation(client, cand):
    for bad in [{"experienceYears": -1}, {"experienceYears": 99}, {"fullName": "x"},
                {"skills": ["a"] * 61}, {"skills": ["x" * 61]}, {"education": [{"degree": ""}]},
                {"education": [{"degree": "B", "startYear": 1800}]}]:
        assert client.put("/candidates/me", headers=cand["h"], json=bad).status_code == 422, bad


def test_candidate_cannot_see_other_profiles(client, cand, cand2):
    assert client.get("/candidates/me", headers=cand2["h"]).json()["email"] == "cand2@example.com"


def test_recruiter_profile_and_company_management(client, rec, job):
    p = client.get("/recruiters/me", headers=rec["h"]).json()
    assert p["companyName"] == "Acme Corp" and p["recruiterName"] == "Rita Recruiter"
    r = client.put("/recruiters/me", headers=rec["h"], json={"company": {"website": "https://acme.com", "industry": "SaaS"}})
    assert r.status_code == 200
    r = client.put("/recruiters/me", headers=rec["h"], json={"company": {"size": "50-200"}})   # merges, not replaces
    c = r.json()["company"]
    assert c == {"website": "https://acme.com", "industry": "SaaS", "size": "50-200", "location": None, "description": None}
    # renaming the company updates the company shown on existing jobs
    client.put("/recruiters/me", headers=rec["h"], json={"companyName": "Acme Global"})
    assert client.get(f"/jobs/{job['id']}", headers=rec["h"]).json()["company"] == "Acme Global"
    assert client.get("/auth/me", headers=rec["h"]).json()["companyName"] == "Acme Global"


def test_recruiter_profile_validation(client, rec):
    assert client.put("/recruiters/me", headers=rec["h"], json={"companyName": "x"}).status_code == 422
