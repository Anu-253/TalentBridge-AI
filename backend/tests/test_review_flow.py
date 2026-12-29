def test_submission_review(client,cand,rec,job):
    h=cand["h"]
    assert client.get("/jobs?sortBy=match",headers=h).json()["items"][0]["match"] is None
    assert client.get("/candidates/me/readiness",headers=h).json()["overallScore"] is None
    body={"jobId":job["id"]}
    assert client.post("/applications",headers=h,json=body).status_code==422
    client.put("/candidates/me",headers=h,json={"skills":["React"]})
    submitted=client.post("/applications",headers=h,json=body).json()
    assert submitted["status"]=="applied"
    endpoint="/jobs/"+job["id"]+"/applicants"
    for _ in range(2):
        assert client.get(endpoint,headers=rec["h"]).json()["items"][0]["status"]=="applied"
    path="/applications/"+submitted["id"]+"/status"
    assert client.patch(path,headers=rec["h"],json={"status":"reviewing"}).status_code==200
    assert client.get("/applications/me",headers=h).json()["items"][0]["status"]=="reviewing"
    assert client.get("/recruiters/me/dashboard",headers=rec["h"]).json()["stats"]["reviewing"]==1

def test_legacy_empty_application(db,client,cand,rec,job):
    from app.config.database import APPLICATIONS, CANDIDATES
    from app.utils.timeutil import utcnow
    from bson import ObjectId
    entry = db[APPLICATIONS].insert_one(dict(jobId=ObjectId(job["id"]),candidateId=db[CANDIDATES].find_one()["_id"],
                   profileSnapshot={"skills":[]},status="applied",appliedAt=utcnow(),updatedAt=utcnow()))
    report=client.get("/applications/"+str(entry.inserted_id)+"/report",headers=rec["h"])
    assert report.status_code==200 and report.json()["match"] is None
    item=client.get("/jobs/"+job["id"]+"/applicants",headers=rec["h"]).json()["items"][0]
    assert item["rank"] is None and item["match"] is None
