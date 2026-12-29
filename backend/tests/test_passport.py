import base64
import httpx
import pytest
from app.routes import passport


def fake(self, request, **kw):
    assert request.url.host == "api.github.com" and request.method == "GET"
    path = request.url.path
    if path.endswith("/commits/HEAD"):
        data = {"sha": "a" * 40, "commit": {"tree": {"sha": "b" * 40}}}
    elif "/git/trees/" in path:
        data = {
            "tree": [
                dict(path=p, mode="100644", type="blob", size=99, sha="c" * 40)
                for p in [
                    "main.py",
                    "tests/test_one.py",
                    "node_modules/index.js",
                    "src/my file.sql",
                    "README.md",
                ]
            ]
        }
    else:
        data = {
            "content": base64.b64encode(
                b"# secret sample\nfrom fastapi import FastAPI"
            ).decode()
        }
    return httpx.Response(200, json=data, request=request)


def test_scan_data(monkeypatch):
    monkeypatch.setattr(httpx.Client, "send", fake)
    r = passport.inspect_repo("sample/demo")
    assert r["scanned"] == 2 and r["files"] == 4
    assert "secret sample" not in str(r) and "JavaScript" not in str(r)
    assert "main.py#L2" in str(r) and "my%20file.sql" in str(r)
    assert "Testing" in str(r)


@pytest.mark.parametrize(
    "repo",
    [
        "https://example.com/a/b",
        "../bad",
        "https://github.com/a/..",
        "foo/b?x=1",
        "x/y/tree/main",
    ],
)
def test_invalid(client, cand, repo):
    assert (
        client.post(
            "/passport/scan", headers=cand["h"], json={"repository": repo}
        ).status_code
        == 422
    )


def test_permissions(client, cand, cand2, rec, rec2, job, monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(httpx.Client, "send", fake)
        result = passport.inspect_repo("sample/demo")
    monkeypatch.setattr(passport, "inspect_repo", lambda repo: result)
    assert client.get("/passport").status_code == 401
    assert client.get("/passport", headers=rec["h"]).status_code == 403

    def scan():
        return client.post(
            "/passport/scan",
            headers=cand["h"],
            json={"repository": "https://github.com/sample/demo"},
        ).json()["projects"][0]["id"]

    project = scan()
    assert not client.get("/passport", headers=cand2["h"]).json()["projects"]
    client.put("/candidates/me", headers=cand["h"], json={"skills": ["Python"]})
    aid = client.post(
        "/applications", headers=cand["h"], json={"jobId": job["id"]}
    ).json()["id"]
    url = "/passport/application/" + aid
    grant = "/passport/" + project + "/share/" + aid

    def read():
        return client.get(url, headers=rec["h"]).json()

    assert read() == []
    assert (
        client.put(grant, headers=cand2["h"], json={"shared": True}).status_code == 404
    )
    assert client.put(grant, headers=cand["h"], json={"shared": True}).is_success
    assert read() == [{k: v for k, v in result.items() if k != "tips"}]
    assert client.get(url, headers=rec2["h"]).status_code == 404
    client.put(grant, headers=cand["h"], json={"shared": False})
    assert not read()
    client.put(grant, headers=cand["h"], json={"shared": True})
    fresh = scan()
    assert not read() and fresh != project
    assert (
        client.put(grant, headers=cand["h"], json={"shared": True}).status_code == 404
    )
    assert not client.delete("/passport/" + fresh, headers=cand["h"]).json()["projects"]


def test_unavailable(monkeypatch):
    def fail(*args, **kwargs):
        raise httpx.ReadTimeout("timeout")

    monkeypatch.setattr(httpx.Client, "send", fail)
    with pytest.raises(passport.HTTPException) as error:
        passport.inspect_repo("test/demo")
    assert error.value.status_code == 502


def test_manifest_scan(monkeypatch):
    def mock(client, path, end):
        if path == "commits/HEAD":
            return {"sha": "a" * 40, "commit": {"tree": {"sha": "b" * 40}}}
        if path.startswith("git/trees/"):
            return {
                "tree": [
                    dict(path=p, mode="100644", type="blob", size=100, sha=str(i) * 40)
                    for i, p in enumerate(
                        [
                            "requirements.txt",
                            "package.json",
                            "index.html",
                            "style.css",
                            "compose.yaml",
                        ]
                    )
                ]
            }
        content = (
            b"fastapi>=0.115\nscikit-learn==1.6"
            if path.endswith("0")
            else b'{"dependencies":{"react":"19"}}'
        )
        return {"content": base64.b64encode(content).decode()}

    monkeypatch.setattr(passport, "github", mock)
    result = passport.inspect_repo("test/demo")
    assert {"React", "FastAPI", "Scikit-learn", "HTML", "CSS", "Docker Compose"} <= {
        e["skill"] for e in result["evidence"]
    }


def test_defense(client, cand, cand2, rec, rec2, job, monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(httpx.Client, "send", fake)
        result = passport.inspect_repo("sample/demo")
    monkeypatch.setattr(passport, "inspect_repo", lambda repo: result)
    h = cand["h"]
    p = client.post(
        "/passport/scan", headers=h, json={"repository": "sample/demo"}
    ).json()["projects"][0]["id"]
    url = "/defense/" + p
    assert client.post(url + "/start", headers=cand2["h"]).status_code == 404
    assert client.post(url + "/start", headers=rec["h"]).status_code == 403
    d = client.post(url + "/start", headers=h).json()
    client.put("/candidates/me", headers=h, json={"skills": ["Python"]})
    a = client.post("/applications", headers=h, json={"jobId": job["id"]}).json()["id"]
    share = "/passport/" + p + "/share/" + a
    grant = url + "/" + d["session"] + "/share/" + a
    read = "/passport/application/" + a
    client.put(share, headers=h, json={"shared": True})
    assert client.put(grant, headers=h, json={"shared": True}).status_code == 409
    from app.routes import defense
    monkeypatch.setattr(client.app.dependency_overrides[defense.get_settings](),"pip_local",True)
    def model(messages,allowed,remaining):
        assert "private-example" in messages[-1]["content"]
        if "Trade-offs" in messages[-1]["content"]:
            return {"reply":"Show a request example.||Why choose an API instead of a batch process?"}
        raise httpx.ReadTimeout("model asleep")
    monkeypatch.setattr(defense,"local_step",model)
    for i in range(5):
        payload = {
            "turn": i,
            "session": d["session"],
            "answer": "I built an API with private-example.",
        }
        res = client.post(url + "/answer", headers=h, json=payload)
        assert res.status_code == 200, res.text
        d = res.json()
        if i==1:
            assert d["current"]["prompt"].startswith("Why choose") and d["rows"][1]["coach"]=="Show a request example."
        if i == 0:
            assert "server interaction" in d["current"]["prompt"]
        assert client.post(url + "/answer", headers=h, json=payload).status_code == 409
    assert len(d["summary"]["topics"]) == 5 and d["current"] is None
    assert "practice" not in client.get(read, headers=rec["h"]).text
    assert client.put(grant, headers=h, json={"shared": True}).is_success
    r = client.get(read, headers=rec["h"])
    assert "practice" in r.text and "private-example" not in r.text
    assert client.get(read, headers=rec2["h"]).status_code == 404
    client.put(share, headers=h, json={"shared": False})
    client.put(share, headers=h, json={"shared": True})
    assert "practice" not in client.get(read, headers=rec["h"]).text
    client.post(url + "/start", headers=h)
    assert client.put(grant, headers=h, json={"shared": True}).status_code == 409
