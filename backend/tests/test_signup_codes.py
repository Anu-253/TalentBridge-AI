from datetime import timedelta
import pytest
from app.auth import signup
from app.utils.timeutil import utcnow

data=dict(email="signup@example.com",password="Sample!123",fullName="New User")
url="/auth/candidate/register"

def verify(client,r,code):
    return client.post("/auth/verify-email",json={"challenge":r.json()["challenge"],"code":code})

@pytest.mark.parametrize("role",["candidate","recruiter"])
def test_signup_gate(client,db,role):
    payload=dict(data) if role=="candidate" else dict(email=data["email"],password=data["password"],companyName="Test",recruiterName="New User")
    r=client.post(f"/auth/{role}/register",json=payload)
    assert r.status_code==202 and "accessToken" not in r.json()
    assert db.users.count_documents({})==0 and db[role+"s"].count_documents({})==0
    assert client.post(f"/auth/{role}/login",json=data).status_code==401
    assert client.post("/auth/token",data={"username":data["email"],"password":data["password"]}).status_code==401
    code=client.codes[data["email"]]
    assert code not in db.pending_signups.find_one().values()
    assert verify(client,r,code).status_code==201
    assert verify(client,r,code).status_code==400
    assert db.users.find_one()["emailVerifiedAt"]

def test_attempts_and_expiry(client,db):
    r=client.post(url,json=data)
    code=client.codes[data["email"]]
    for i in range(5):
        assert verify(client,r,"000000" if code!="000000" else "111111").status_code==400
    assert verify(client,r,code).status_code==400
    assert client.post(url,json=data).status_code==429
    db.pending_signups.update_one({},{"$set":{"resendAt":utcnow()-timedelta(minutes=2)}})
    new=client.post(url,json=data)
    assert new.status_code==202
    assert verify(client,r,code).status_code==400
    db.pending_signups.update_one({},{"$set":{"expires":utcnow()-timedelta(minutes=1)}})
    assert verify(client,new,client.codes[data["email"]]).status_code==400
    assert not db.users.find_one()

def test_mail_error(client,db,monkeypatch):
    def failed(*args):raise OSError("private details")
    monkeypatch.setattr(signup,"send_code",failed)
    r=client.post(url,json=data)
    assert r.status_code==503 and "private details" not in r.text
    assert not db.users.find_one() and not db.pending_signups.find_one()
