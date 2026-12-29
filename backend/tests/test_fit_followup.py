def test_experience_and_applied_gaps(client,cand,job):
    h=cand["h"]
    def save(n):
        r=client.put("/candidates/me",headers=h,json={"experienceYears":n})
        assert r.status_code==200 and r.json()["experienceYears"]==n
        assert client.get("/candidates/me",headers=h).json()["experienceYears"]==n
        return client.get("/jobs/"+job["id"],headers=h).json()["match"]
    client.put("/candidates/me",headers=h,json={"skills":["React"]})
    before=save(1.5)
    assert not before["experienceMet"]
    assert client.post("/applications",headers=h,json={"jobId":job["id"]}).status_code==201
    after=save(5)
    assert after["experienceMet"] and after["score"]>before["score"]
    def ask(**kw):
        return client.post("/agents/run",headers=h,json=kw).json()
    assert ask(focus="openings",location="Bengaluru")["alreadyApplied"]==1
    assert "TypeScript" in str(ask(focus="gaps",jobId=job["id"])["checks"])
    assert "TypeScript" in str(ask(focus="brief")["checks"])
    save(0)
