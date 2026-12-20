from app.db import Chunk, Page, Session, User
from app.services.fields import extract_fields
from app.workers import process
from sqlalchemy import select
from test_api import api, signup, upload

invoice = b"""Invoice number: INV-019
Vendor name: Paper Leaf
Customer name: Harbor Ltd
Invoice date: 2026-03-12
Due date: 2026-04-12
Item: Notebook | 2 | 100 | 200
Subtotal: 200
Tax: 10
Total amount: INR 210"""


def test_extraction():
    data, _ = extract_fields("Invoice", invoice.decode())
    assert data["line_items"][0]["amount"] == "200" and data["total_amount"] == "210"
    assert extract_fields("Resume", "Name: Mira\nSkills: Python")[0]["skills"] == "Python"
    assert extract_fields("Contract", "Contract date: 2026-02-31")[0]["contract_date"] is None
    assert extract_fields("Other", "Notes")[0]["author"] is None


def test_pipeline(client):
    c = client
    a = signup(c)
    key = upload(c, a, invoice)
    d = api + "/documents/" + key
    row = c.get(d, headers=a).json()
    assert row["status"] == "Completed" and row["category"] == "Invoice", row
    process.run(key)
    with Session() as s:
        assert len(list(s.scalars(select(Page)))) == 1
    assert c.patch(d, json={"name": "May"}, headers=a).status_code == 200
    values = row["fields"]
    values["vendor_name"] = "=cmd"
    assert (
        c.patch(
            api + "/ai/extract", json=dict(document_id=key, values=values), headers=a
        ).status_code
        == 200
    )
    assert "'=cmd" in c.get(d + "/export/csv", headers=a).text
    assert c.get(d + "/export/json", headers=a).json()["vendor_name"] == "=cmd"
    b = signup(c, "other")
    second = upload(c, b, invoice.replace(b"210", b"500"))
    q = {"query": "What is the total amount?"}
    for mode in ["semantic", "keyword", "hybrid"]:
        url = api + "/search/" + mode
        assert {r["document_id"] for r in c.post(url, json=q, headers=a).json()} == {key}
        assert c.post(url, json={**q, "documents": [second]}, headers=a).status_code == 404
    r = c.post(api + "/ai/chat", json=q, headers=a).json()
    assert "210" in r["text"] and r["sources"][0]["name"] == "May.txt"
    chat = api + "/conversations/" + r["conversation_id"]
    assert c.get(chat, headers=b).status_code == 404
    assert c.get(chat, headers=a).json()["messages"][1]["sources"]
    assert '"done"' in c.post(api + "/ai/chat/stream", json=q, headers=a).text
    assert c.get(api + "/analytics/dashboard", headers=a).json()["completed"] == 1
    assert c.get(api + "/admin", headers=a).status_code == 403
    with Session() as s:
        u = s.scalar(select(User).where(User.name == "alice"))
        u.admin = True
        s.commit()
    assert c.get(api + "/admin", headers=a).json()["total"] == 2
    assert c.delete(d, headers=a).status_code == 200
    with Session() as s:
        assert len(list(s.scalars(select(Chunk)))) == 1
    assert c.get(chat, headers=a).json()["messages"][1]["sources"] == []


def test_failure(client):
    h = signup(client)
    url = api + "/documents/" + upload(client, h, b"   ")
    assert client.get(url, headers=h).json()["status"] == "Failed"
    assert client.post(url + "/reprocess", headers=h).status_code == 202
