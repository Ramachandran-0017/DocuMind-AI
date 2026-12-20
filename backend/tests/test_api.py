from app.api import auth
from app.config import cfg, files
from app.db import Doc, Session

api = "/api/v1"


def signup(c, name="alice"):
    r = c.post(
        api + "/auth/register",
        json=dict(email=name + "@example.com", name=name, password="Testing12345"),
    )
    assert r.status_code == 201, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def upload(c, h, data=b"Hello document"):
    r = c.post(api + "/documents/upload", headers=h, files={"file": ("test.txt", data)})
    assert r.status_code == 202, r.text
    return r.json()["id"]


def test_sessions(client):
    c = client
    h = signup(c)
    assert c.get(api + "/auth/me", headers=h).status_code == 200
    old = c.cookies["dm_refresh"]
    r = c.post(api + "/auth/refresh")
    assert r.status_code == 200 and c.cookies["dm_refresh"] != old
    assert c.get(api + "/auth/me", headers=h).status_code == 401
    c.post(api + "/auth/logout")
    assert c.post(api + "/auth/refresh").status_code == 401
    c.cookies.set("dm_refresh", old, path="/api/v1/auth")
    assert c.post(api + "/auth/refresh").status_code == 401
    assert (
        c.post(
            api + "/auth/login", json={"email": "alice@example.com", "password": "Testing12345"}
        ).status_code
        == 200
    )


def test_reset(client, monkeypatch):
    h = signup(client)
    out = []
    monkeypatch.setattr(cfg, "smtp_host", "mock")
    monkeypatch.setattr(auth, "send_reset", lambda _, raw: out.append(raw))
    client.post(api + "/auth/forgot-password", json={"email": "alice@example.com"})
    payload = dict(token=out[0], password="Replacement1")
    assert client.post(api + "/auth/reset-password", json=payload).status_code == 200
    assert client.post(api + "/auth/reset-password", json=payload).status_code == 401
    assert client.get(api + "/auth/me", headers=h).status_code == 401


def test_documents(client):
    c = client
    h = signup(c)
    key = upload(c, h)
    url = api + "/documents/" + key
    assert c.get(url + "/text", headers=h).json()[0]["text"] == "Hello document"
    assert c.get(url + "/download", headers=h).content == b"Hello document"
    assert (
        c.post(
            api + "/documents/upload", headers=h, files={"file": ("fake.png", b"txt")}
        ).status_code
        == 422
    )
    other = signup(c, "bob")
    for suffix in ["", "/status", "/text", "/download"]:
        assert c.get(url + suffix, headers=other).status_code == 404
    assert c.delete(url, headers=other).status_code == 404
    assert c.get(api + "/documents", headers=other).json()["total"] == 0
    assert c.delete(url, headers=h).status_code == 200
    assert not (files / key).exists()
    with Session() as s:
        assert s.get(Doc, key) is None
