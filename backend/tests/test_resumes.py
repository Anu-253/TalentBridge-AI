import io

import docx
import pytest

from tests.conftest import JOB, auth, make_pdf

RESUME_LINES = ["Jane Doe", "jane@example.com", "5 years of experience", "B.Tech Computer Science",
                "Skills: ReactJS, TypeScript, CSS3, Node, REST API, MySQL, Python"]


def up(client, who, data, name="cv.pdf", ctype="application/pdf", **form):
    return client.post("/resumes", headers=who["h"], files={"file": (name, data, ctype)}, data=form)


def test_pdf_upload_extracts_text_parses_and_updates_profile(client, cand):
    r = up(client, cand, make_pdf(RESUME_LINES))
    assert r.status_code == 201
    b = r.json()
    assert b["version"] == 1 and b["fileName"] == "cv.pdf" and b["sizeBytes"] > 0
    assert set(b["parsed"]["skills"]) >= {"React", "TypeScript", "CSS", "Node.js", "REST APIs", "MySQL", "Python"}
    assert b["parsed"]["experienceYears"] == 5 and b["parsed"]["provider"] == "mock-deterministic"
    assert "extractedText" not in b and "Jane Doe" in b["textPreview"]
    prof = client.get("/candidates/me", headers=cand["h"]).json()
    assert "React" in prof["skills"] and prof["experienceYears"] == 5
    detail = client.get(f"/resumes/{b['id']}", headers=cand["h"]).json()
    assert "jane@example.com" in detail["extractedText"]


def test_versioning_and_listing(client, cand):
    up(client, cand, make_pdf(["Python developer"]))
    r2 = up(client, cand, make_pdf(["Python and Docker developer"]))
    assert r2.json()["version"] == 2
    lst = client.get("/resumes", headers=cand["h"]).json()
    assert [x["version"] for x in lst] == [2, 1]


def test_apply_to_profile_false_leaves_profile(client, cand):
    up(client, cand, make_pdf(["Python Docker"]), applyToProfile="false")
    assert client.get("/candidates/me", headers=cand["h"]).json()["skills"] == []


def test_docx_upload(client, cand):
    d = docx.Document(); d.add_paragraph("Skills: Python, Django, PostgreSQL. 3 years experience.")
    buf = io.BytesIO(); d.save(buf)
    r = up(client, cand, buf.getvalue(), "cv.docx")
    assert r.status_code == 201 and {"Python", "Django", "PostgreSQL"} <= set(r.json()["parsed"]["skills"])


@pytest.mark.parametrize("name,data,code", [
    ("cv.exe", b"MZ....", 415), ("cv.doc", b"\xd0\xcf\x11\xe0", 415), ("cv.txt", b"hello", 415),
    ("cv.pdf", b"this is not a pdf", 415),                  # extension lies
    ("cv.pdf", b"", 422),
    ("../../etc/passwd.pdf", b"%PDF-1.4 broken", 422),      # path traversal name is sanitised; content is corrupt
])
def test_invalid_uploads(client, cand, name, data, code):
    assert up(client, cand, data, name).status_code == code


def test_oversize_rejected(client, cand, monkeypatch):
    from app.config.settings import get_settings
    s = get_settings()
    monkeypatch.setattr(type(s), "max_upload_bytes", property(lambda self: 1024))
    assert up(client, cand, b"%PDF-" + b"0" * 5000).status_code == 413


def test_image_only_pdf_rejected_clearly(client, cand):
    from reportlab.pdfgen import canvas
    buf = io.BytesIO(); c = canvas.Canvas(buf); c.rect(10, 10, 50, 50); c.save()
    r = up(client, cand, buf.getvalue())
    assert r.status_code == 422 and "No text" in r.json()["detail"]


def test_resume_access_control_and_download(client, cand, cand2, rec, rec2, job):
    rid = up(client, cand, make_pdf(RESUME_LINES)).json()["id"]
    assert client.get(f"/resumes/{rid}", headers=cand2["h"]).status_code == 404
    assert client.get(f"/resumes/{rid}", headers=rec["h"]).status_code == 404        # no application yet
    client.post("/applications", json={"jobId": job["id"]}, headers=cand["h"])
    assert client.get(f"/resumes/{rid}", headers=rec["h"]).status_code == 200        # applied to rec's job
    assert client.get(f"/resumes/{rid}", headers=rec2["h"]).status_code == 404       # other recruiter
    f = client.get(f"/resumes/{rid}/file", headers=rec["h"])
    assert f.status_code == 200 and f.content[:5] == b"%PDF-"
    assert client.get(f"/resumes/{rid}/file", headers=cand2["h"]).status_code == 404
    assert client.get(f"/resumes/{rid}").status_code == 401
    assert client.post("/resumes", files={"file": ("a.pdf", b"x", "application/pdf")}, headers=rec["h"]).status_code == 403


def test_application_attaches_latest_resume_and_recruiter_sees_recently_added_skills(client, cand, rec, job):
    up(client, cand, make_pdf(["Python 3 years experience"]))
    up(client, cand, make_pdf(["Python TypeScript Testing 3 years experience"]))
    a = client.post("/applications", json={"jobId": job["id"]}, headers=cand["h"]).json()
    assert a["resumeId"]
    row = client.get(f"/jobs/{job['id']}/applicants", headers=rec["h"]).json()["items"][0]
    assert row["resume"]["version"] == 2 and set(row["resume"]["recentlyAdded"]) == {"TypeScript", "Testing"}
    rep = client.get(f"/applications/{a['id']}/report", headers=rec["h"]).json()
    assert rep["simulation"]["delta"] > 0 and rep["simulation"]["now"] == row["match"]["score"]
