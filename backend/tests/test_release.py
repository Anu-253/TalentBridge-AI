def test_scope(client, cand, job):
    def count(**filters):
        return client.post("/agents/run", headers=cand["h"],json=dict(focus="openings",keyword="React and CSS",**filters)).json()["checks"][0]["count"]
    assert count() == 1
    assert count(remote=True) == count(fresher=True) == 0

def test_limits(client,monkeypatch):
    monkeypatch.setattr("app.limits.time",lambda: 1800000000)
    for _ in range(12):
        assert client.post("/auth/candidate/register",json={}).status_code==422
    r=client.post("/auth/recruiter/register",json={})
    assert r.status_code==429 and r.headers["Retry-After"]=="60"
    assert r.headers["Cache-Control"]=="no-store"
    assert client.get("/health").status_code==200
    monkeypatch.setattr("app.limits.time",lambda: 1800000060)
    assert client.post("/auth/recruiter/register",json={}).status_code==422
