def test_conversation(client,cand,cand2,rec,rec2,job):
    client.put("/candidates/me",headers=cand["h"],json={"skills":["Python"]})
    a=client.post("/applications",json={"jobId":job["id"]},headers=cand["h"]).json()
    url="/inbox/"+a["id"]
    def feed(who):
        return client.get("/inbox",headers=who["h"]).json()["alerts"]
    assert feed(rec)[0]["kind"]=="new"
    for stranger in (cand2,rec2):
        assert not feed(stranger)
        assert client.get(url,headers=stranger["h"]).status_code==404
        assert client.post(url,json={"text":"no"},headers=stranger["h"]).status_code==404
    for who in (cand,rec):
        assert client.post(url,json={"text":"Hello"},headers=who["h"]).status_code==201
    assert [m["mine"] for m in client.get(url,headers=cand["h"]).json()]==[True,False]
    client.post("/inbox/seen",json={"ids":[m["id"] for m in feed(cand)]},headers=cand["h"])
    assert not any(m["unread"] for m in feed(cand))
    assert any(m["unread"] for m in feed(rec))
    for s in ("shortlisted","interview","offered","hired"):
        assert client.patch("/applications/"+a["id"]+"/status",headers=rec["h"],json={"status":s}).status_code==200
        assert any(m["kind"]==s and m["unread"] for m in feed(cand))
        for who,path in ((cand,"candidates"),(rec,"recruiters")):
            assert client.get("/"+path+"/me/dashboard",headers=who["h"]).status_code==200
