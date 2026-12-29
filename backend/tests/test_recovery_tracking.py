from app.routes import auth
from app.config.settings import get_settings
from datetime import timedelta
from app.utils.timeutil import utcnow

def test_recover(client,cand,db,monkeypatch):
    cfg=client.app.dependency_overrides[get_settings]()
    monkeypatch.setattr(cfg,"environment","demo")
    sent=[]
    monkeypatch.setattr(auth,"deliver",lambda s,a,c:sent.append(c))
    def request(email):
        return client.post("/auth/forgot-password",json={"email":email}).json()
    assert request("missing@example.com")==request("cand@example.com")
    request("cand@example.com")
    assert len(sent)==1
    body={"code":sent[0],"password":"AnotherPass9!"}
    assert client.post("/auth/reset-password",json=body).status_code==200
    assert client.post("/auth/reset-password",json=body).status_code==400
    assert client.get("/auth/me",headers=cand["h"]).status_code==401
    login=client.post("/auth/candidate/login",json={"email":"cand@example.com","password":body["password"]})
    assert client.get("/auth/me",headers={"Authorization":"Bearer "+login.json()["accessToken"]}).status_code==200
    db.users.update_one({"email":"cand@example.com"},{"$set":{"resetDigest":auth.digest(sent[0]),"resetUntil":utcnow()-timedelta(minutes=1)}})
    assert client.post("/auth/reset-password",json=body).status_code==400

def test_tracking(client,cand,rec,job):
    client.put("/candidates/me",headers=cand["h"],json={"skills":["SQL"]})
    app=client.post("/applications",headers=cand["h"],json={"jobId":job["id"]}).json()
    for status in ["reviewing","reviewing","shortlisted"]:
        assert client.patch("/applications/"+app["id"]+"/status",headers=rec["h"],json={"status":status}).status_code==200
    result=client.get("/applications/me",headers=cand["h"]).json()["items"][0]
    assert [v["status"] for v in result["history"]]==["applied","reviewing","shortlisted"]
