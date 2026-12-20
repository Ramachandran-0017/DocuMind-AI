"""Run against a disposable local Compose project after docker compose up --wait."""

import secrets
import time
from pathlib import Path

import httpx


def smoke():
    password = secrets.token_urlsafe(24)
    with httpx.Client(base_url="http://localhost:8080/api/v1/", timeout=180) as client:
        session = (
            client.post(
                "auth/register",
                json={
                    "email": secrets.token_hex(10) + "@example.org",
                    "name": "Smoke Test",
                    "password": password,
                },
            )
            .raise_for_status()
            .json()
        )
        client.headers["Authorization"] = "Bearer " + session["access_token"]
        try:
            data = Path("docs/samples/invoice.txt").read_bytes()
            key = (
                client.post("documents/upload", files={"file": ("invoice.txt", data)})
                .raise_for_status()
                .json()["id"]
            )
            for _ in range(150):
                status = client.get(f"documents/{key}/status").raise_for_status().json()["status"]
                if status in ("Completed", "Failed"):
                    break
                time.sleep(2)
            assert status == "Completed", status
            reply = (
                client.post(
                    "ai/chat", json={"query": "What is the total amount?", "documents": [key]}
                )
                .raise_for_status()
                .json()
            )
            assert "210" in reply["text"] and reply["sources"][0]["document_id"] == key
            print("Compose smoke test passed")
        finally:
            client.request("DELETE", "auth/me", json={"password": password}).raise_for_status()


if __name__ == "__main__":
    smoke()
