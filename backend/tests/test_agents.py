from types import SimpleNamespace
from app.routes.agents import choose

def test_assistant(client,cand,cand2,job,rec,rec2):
    def ask(who,**goal):
        return client.post("/agents/run",headers=who["h"],json=goal)
    assert client.post("/agents/run",json={}).status_code==401
    assert ask(cand,focus="queue").status_code==403
    assert ask(rec,focus="gaps").status_code==403
    assert "Add skills" in ask(cand).text and "%" not in ask(cand).text
    client.put("/candidates/me",headers=cand["h"],json={"skills":["React"]})
    assert "React" in ask(cand,location="bengaluru").text
    assert "React" not in ask(cand,location="Pune").text
    assert client.post("/applications",headers=cand["h"],json={"jobId":job["id"]}).status_code==201
    assert "Submitted" in ask(cand).text and "Submitted" not in ask(cand2).text
    assert "awaiting first review" in ask(rec).text
    assert job["title"] not in ask(rec2).text
    assert ask(cand,focus="openings").json()["checks"][0]["count"]==0

def test_guard(monkeypatch):
    import groq
    class Fake:
        def __init__(self,**kw): self.chat=self.completions=self
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def create(self,**kw): return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=self.reply))])
    monkeypatch.setattr(groq,"Groq",Fake)
    cfg=SimpleNamespace(agent_planner=True,groq_api_key="fake",groq_model="test")
    Fake.reply="reject"
    assert choose(cfg,"candidate",["updates","gaps"],{})==("updates",False)
    Fake.reply="gaps"
    assert choose(cfg,"candidate",["updates","gaps"],{})==("gaps",True)

def test_chat_checks(client, job, cand, rec, rec2):
    def check(who, focus, **kw):
        return client.post("/agents/run",headers=who["h"],json=dict(focus=focus,**kw))
    assert check(cand,"people").status_code == 403
    assert check(rec,"why").status_code == 403
    client.put("/candidates/me",headers=cand["h"],json={"skills":["React","SQL"]})
    assert client.post("/applications",headers=cand["h"],json={"jobId":job["id"]}).status_code==201
    assert "current profile" in check(cand,"why").text
    assert check(rec,"people",skills=["react","SQL"]).json()["checks"][0]["count"]==1
    assert check(rec,"people",skills=["React","Python"]).json()["checks"][0]["count"]==0
    assert check(rec2,"people").json()["checks"][0]["count"]==0

def test_pip(client,cand,rec2,job,monkeypatch):
    from app.routes import agents
    import httpx
    def ask(who):
        return client.post("/agents/chat",headers=who["h"],json={"question":"Senior Frontend Engineer"})
    assert ask(cand).json()["mode"]=="basic"
    monkeypatch.setattr(client.app.dependency_overrides[agents.get_settings](),"pip_local",True)
    steps=iter([{"action":"openings"},{"action":"gaps"},{"action":"answer","reply":"Please add skills."}])
    monkeypatch.setattr(agents,"local_step",lambda messages, allowed, remaining:next(steps))
    result=ask(cand).json()
    assert len(result["checks"])==2 and job["title"] in str(result["sources"])
    monkeypatch.setattr(agents,"local_step",lambda *args:{"action":"answer","reply":"Hi"})
    assert job["title"] not in ask(rec2).text
    monkeypatch.setattr(agents,"local_step",lambda *args:{"action":"people"})
    assert ask(cand).json()["mode"]=="fallback"
    def offline(*args):raise httpx.ConnectError("offline")
    monkeypatch.setattr(agents,"local_step",offline)
    assert ask(cand).json()["mode"]=="fallback"

def test_assist(client,rec,cand):
    def ask(who,q):
        return client.post("/agents/assist",headers=who["h"],json={"question":q}).json()
    assert "Pip" in ask(rec,"what's up")["reply"]
    assert ask(cand,"what should i learn")["goal"]["focus"]=="gaps"
    assert ask(rec,"who is waiting for review")["goal"]["focus"]=="queue"
    assert "checks" not in ask(cand,"who is waiting for review")

def test_city_alias_and_short_replies(client,job,cand,rec):
    def ask(user):
        return client.post("/agents/assist",headers=user["h"],json={"question":"ok!"}).json()["reply"]
    assert "applications" in ask(cand)
    assert "pipeline" in ask(rec)
    result=client.post("/agents/run",headers=rec["h"],json={"focus":"pipeline","location":"Bangalore"})
    assert job["title"] in result.text

def test_pip_quick(client,cand):
    for q in ["hi","I know Python and SQL. What should I learn next to become a Data Engineer?"]:
        result=client.post("/agents/chat",headers=cand["h"],json={"question":q}).json()
        assert result["mode"]=="quick" and "added skills" not in result["reply"]
