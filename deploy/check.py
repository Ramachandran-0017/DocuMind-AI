"""CI check against disposable PostgreSQL/pgvector with an in-memory Storage transport."""

import os
import secrets
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import event

os.environ.update(
    SUPABASE_URL="https://storage.invalid",
    SUPABASE_SECRET_KEY=secrets.token_urlsafe(),
    JWT_SECRET=secrets.token_urlsafe(48),
    ORIGIN="https://documind.test",
)
assert os.environ["DATABASE_URL"].endswith("@localhost:5432/documind_test")
from api.index import app  # noqa: E402, I001
from app.db import engine  # noqa: E402

# The job's PostgreSQL service has no TLS listener. Production always requires TLS.


@event.listens_for(engine, "do_connect")
def test_connection(dialect, conn_rec, cargs, cparams):
    cparams["sslmode"] = "disable"


objects = {}


def storage(method, url, headers, content, timeout):
    assert url.startswith("https://storage.invalid/storage/v1/object/documind/")
    assert headers["apikey"] == os.environ["SUPABASE_SECRET_KEY"]
    if method == "POST":
        objects[url] = content
    if method == "DELETE":
        del objects[url]
    return httpx.Response(200, content=objects.get(url, b""), request=httpx.Request(method, url))


def check_import(c):
    from tempfile import TemporaryDirectory

    from app.api.auth import hasher
    from app.db import Base, Chunk, Doc, Page, User
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    from deploy.transfer import migrate

    source = create_engine("sqlite://")
    Base.metadata.create_all(source)
    password = secrets.token_urlsafe()
    message = b"Total amount: INR 210"
    with TemporaryDirectory() as location, Session(source) as session:
        session.add(
            User(
                id="u",
                name="Test Reader",
                email="transfer@example.org",
                password=hasher.hash(password),
            )
        )
        session.flush()
        session.add(
            Doc(
                id="d",
                name="original.txt",
                ext=".txt",
                size=len(message),
                user_id="u",
                status="Completed",
                pages=1,
            )
        )
        session.flush()
        session.add(Page(id="p", doc_id="d", number=1, text=message.decode(), ocr=False))
        session.flush()
        session.add(Chunk(id="chunk", page_id="p", text=message.decode(), position=0))
        session.commit()
        folder = Path(location)
        (folder / "files").mkdir()
        (folder / "files" / "d").write_bytes(message)
        migrate(source, folder)
        result = c.post(
            "/api/v1/auth/login", json={"email": "transfer@example.org", "password": password}
        ).raise_for_status()
        headers = {"Authorization": "Bearer " + result.json()["access_token"]}
        assert c.get("/api/v1/documents/d/download", headers=headers).content == message
        assert (
            c.post("/api/v1/search/semantic", headers=headers, json={"query": "total amount"})
            .raise_for_status()
            .json()[0]["document_id"]
            == "d"
        )
        c.request(
            "DELETE", "/api/v1/auth/me", headers=headers, json={"password": password}
        ).raise_for_status()
        assert not objects


def register(client):
    password = secrets.token_urlsafe(24)
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": secrets.token_hex(12) + "@example.org",
            "name": "Reader",
            "password": password,
        },
    ).raise_for_status()
    return {"Authorization": "Bearer " + res.json()["access_token"]}, password


with (
    patch("app.services.objects.httpx.request", storage),
    TestClient(app, base_url="https://documind.test") as c,
):
    assert c.get("/api/v1/ready").status_code == 200
    check_import(c)
    a, pa = register(c)
    b, pb = register(c)
    data = Path("docs/samples/invoice.txt").read_bytes()
    doc = (
        c.post("/api/v1/documents/upload", headers=a, files={"file": ("invoice.txt", data)})
        .raise_for_status()
        .json()
    )
    assert doc["status"] == "Completed", doc["status"]
    path = "/api/v1/documents/" + doc["id"]
    assert c.get(path + "/download", headers=b).status_code == 404
    assert c.get(path + "/download", headers=a).content == data
    query = {"query": "What is the total amount?", "documents": [doc["id"]]}
    assert c.post("/api/v1/search/semantic", headers=b, json=query).status_code == 404
    assert c.post("/api/v1/search/semantic", headers=a, json=query).raise_for_status().json()
    reply = c.post("/api/v1/ai/chat", headers=a, json=query).raise_for_status().json()
    assert "210" in reply["text"] and reply["sources"][0]["document_id"] == doc["id"]
    for headers, password in [(a, pa), (b, pb)]:
        c.request(
            "DELETE", "/api/v1/auth/me", headers=headers, json={"password": password}
        ).raise_for_status()
    assert not objects
print("PostgreSQL, vector search, storage adapter and account isolation passed.")
