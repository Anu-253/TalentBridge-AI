from tests.conftest import verified
import pyotp,time

def test_factor(client):
    data=dict(email="secure@example.com",password="Example!123")
    for weak in ("aaaaaaa1!","AAAAAAA1!","Example11","Example!!","Aa1!"):
        r=client.post("/auth/candidate/register",json=dict(data,fullName="Test User",password=weak))
        assert r.status_code==422 and weak not in r.text
    token=verified(client,"/auth/candidate/register",json=dict(data,fullName="Test User")).json()["accessToken"]
    h={"Authorization":"Bearer "+token}
    def setup(code=""):
        return client.post("/auth/mfa",headers=h,json=dict(password=data["password"],code=code)).json()
    otp=pyotp.TOTP(setup()["secret"]).now()
    backup=setup(otp)["backup"]
    assert client.get("/auth/me",headers=h).status_code==401
    def login(code):
        return client.post("/auth/candidate/login",json=dict(data,otp=code))
    assert login("").status_code==403
    assert login(otp).status_code==403
    assert client.post("/auth/token",data=dict(username=data["email"],password=data["password"])).status_code==403
    assert login(backup).status_code==200
