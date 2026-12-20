from datetime import timedelta

import jwt
from app.config import cfg, files
from app.db import Session, Token, now
from app.rag import answers, provider
from sqlalchemy import update
from test_api import api, signup, upload


def test_expiry_and_origin(client):
    h = signup(client)
    claims = jwt.decode(
        h["Authorization"].split()[1], cfg.jwt_secret, algorithms=["HS256"], audience="documind"
    )
    claims["exp"] = now() - timedelta(days=1)
    expired = jwt.encode(claims, cfg.jwt_secret, algorithm="HS256")
    assert (
        client.get(api + "/auth/me", headers={"Authorization": "Bearer " + expired}).status_code
        == 401
    )
    assert (
        client.post(
            api + "/auth/refresh", headers={"Origin": "https://unrelated.example"}
        ).status_code
        == 403
    )
    with Session() as s:
        s.execute(update(Token).values(expires=now() - timedelta(days=1)))
        s.commit()
    assert client.post(api + "/auth/refresh").status_code == 401


def test_rate_limit(client):
    for _ in range(21):
        r = client.post(api + "/auth/forgot-password", json={"email": "demo@example.org"})
    assert r.status_code == 429


def test_settings_and_account(client):
    h = signup(client)
    assert client.get(api + "/ready").status_code == 200
    assert (
        client.patch(
            api + "/auth/me", headers=h, json={"name": "New", "ocr": False, "summarize": False}
        ).status_code
        == 200
    )
    key = upload(client, h)
    for route in ["summarize", "extract", "classify"]:
        assert (
            client.post(api + "/ai/" + route, json={"document_id": key}, headers=h).status_code
            == 200
        )
    assert client.get(api + "/analytics/ml-models", headers=h).json()["selected"]["name"]
    assert client.get(api + "/settings", headers=h).json()["provider"] == "extractive"
    assert (
        client.request(
            "DELETE", api + "/auth/me", headers=h, json={"password": "Testing12345"}
        ).status_code
        == 200
    )
    assert not (files / key).exists()
    assert client.get(api + "/documents", headers=h).status_code == 401


def test_grounding_mock(monkeypatch):
    monkeypatch.setattr(cfg, "provider", "ollama")
    hit = {"keyword": 1, "semantic": 1, "excerpt": "Account balance is 65"}
    monkeypatch.setattr(provider, "complete", lambda *_: ("Account balance is 6 [1]", 12))
    assert answers.answer("balance", [hit])[0] == answers.unknown
    monkeypatch.setattr(provider, "complete", lambda *_: ("Account balance is 65 [1]", 12))
    assert answers.answer("balance", [hit])[2] == 12
