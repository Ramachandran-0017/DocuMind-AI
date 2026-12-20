import os
import tempfile
from pathlib import Path

import pytest

if os.getenv("TEST_DATABASE_URL") and not os.environ["TEST_DATABASE_URL"].endswith(
    "/documind_test"
):
    raise RuntimeError("Use an isolated, disposable documind_test database")

temp = tempfile.TemporaryDirectory()
path = Path(temp.name)
os.environ.update(
    DATA_DIR=str(path),
    DATABASE_URL=os.getenv("TEST_DATABASE_URL", "sqlite:///" + (path / "test.db").as_posix()),
    PROVIDER="extractive",
    REDIS_URL="",
    QDRANT_URL="",
    EMBEDDING_MODEL="lexical",
    SMTP_HOST="",
    SECURE_COOKIE="false",
)
from app.api.auth import limits
from app.db import Base, engine
from app.main import app
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    limits.clear()
    Base.metadata.create_all(engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(engine)
    engine.dispose()


def pytest_sessionfinish(session, exitstatus):
    from app.rag.index import client

    if client.cache_info().currsize:
        client().close()
