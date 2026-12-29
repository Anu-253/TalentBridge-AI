"""Application-scoped messages and notifications derived from recorded events."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.auth.dependencies import get_current_user
from app.config.database import get_db, JOBS, APPLICATIONS, CANDIDATES, RECRUITERS
from app.utils.ids import to_oid
from app.utils.timeutil import aware, utcnow
from .applications import legacy_history

router = APIRouter(prefix="/inbox")


def scope(db, user, app_id=None):
    candidate = user["role"] == "candidate"
    owner = db[CANDIDATES if candidate else RECRUITERS].find_one({"userId": user["_id"]})
    if not owner:
        raise HTTPException(403, "Profile unavailable")
    query = {"_id": to_oid(app_id, "applicationId")} if app_id else {}
    if candidate:
        query["candidateId"] = owner["_id"]
    else:
        query["jobId"] = {"$in": db[JOBS].distinct("_id", {"recruiterId": owner["_id"]})}
    apps = list(db[APPLICATIONS].find(query, {"history":1,"jobId":1,"status":1,"appliedAt":1,
        "updatedAt":1,"profileSnapshot.fullName":1}))
    jobs = {j["_id"]: j for j in db[JOBS].find({"_id":{"$in":[a["jobId"] for a in apps]}})}
    return [(a,jobs[a["jobId"]]) for a in apps if a["jobId"] in jobs]


class Message(BaseModel):
    text: str = Field(min_length=1, max_length=1200)


class Seen(BaseModel):
    ids: list[str] = Field(max_length=100)


@router.post("/seen")
def mark(body: Seen, user=Depends(get_current_user), db=Depends(get_db)):
    ids = [key for key in body.ids if len(key)<=80]
    db.inbox_reads.update_one({"_id":user["_id"]},{"$push":{"ids":{"$each":ids,"$slice":-1000}}},upsert=True)
    return {"ok":True}


@router.get("")
def feed(user=Depends(get_current_user), db=Depends(get_db)):
    candidate = user["role"]=="candidate"
    seen = set((db.inbox_reads.find_one({"_id":user["_id"]}) or {}).get("ids",[]))
    alerts, threads = [], {}
    for a,j in scope(db,user):
        key = str(a["_id"])
        name = j.get("company") if candidate else (a.get("profileSnapshot") or {}).get("fullName")
        label = j["title"]+" · "+(name or ("Hiring team" if candidate else "Candidate"))
        threads[key] = {"id":key,"status":a["status"],"label":label,"at":aware(a["appliedAt"])}
        for i,event in enumerate(a.get("history") or legacy_history(a)):
            if not candidate and i:
                continue
            alerts.append({"id":key+"-"+str(i),"thread":key,"at":aware(event["at"]),
                           "kind":event["status"] if candidate else "new"})
    for m in db.messages.find({"thread":{"$in":list(threads)}},{"text":0}).sort("_id",-1).limit(200):
        t=threads[m["thread"]]
        t["at"]=max(t["at"],aware(m["at"]))
        if m["sender"]!=user["_id"]:
            alerts.append({"id":str(m["_id"]),"thread":m["thread"],"at":aware(m["at"]),"kind":"message"})
    alerts.sort(key=lambda x:x["at"], reverse=True)
    return {"threads":sorted(threads.values(),key=lambda x:x["at"],reverse=True),
            "alerts":[dict(a,unread=a["id"] not in seen) for a in alerts[:100]]}


@router.get("/{app_id}")
def read(app_id:str, user=Depends(get_current_user), db=Depends(get_db)):
    if not scope(db,user,app_id):
        raise HTTPException(404,"Conversation unavailable")
    rows=list(db.messages.find({"thread":app_id.lower()}).sort("_id",-1).limit(100))
    return [{"mine":m["sender"]==user["_id"],"text":m["text"],"at":aware(m["at"])} for m in reversed(rows)]


@router.post("/{app_id}",status_code=201)
def send(app_id:str, body:Message, user=Depends(get_current_user), db=Depends(get_db)):
    if not scope(db,user,app_id):
        raise HTTPException(404,"Conversation unavailable")
    if not body.text.strip():
        raise HTTPException(422,"Write a message first.")
    db.messages.insert_one({"thread":app_id.lower(),"sender":user["_id"],"text":body.text.strip(),"at":utcnow()})
    return {"ok":True}
