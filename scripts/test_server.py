"""Isolated application for browser tests. Launch only via Playwright."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import uvicorn

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    os.environ.update(
        DATA_DIR=folder,
        DATABASE_URL="sqlite:///" + (Path(folder) / "test.db").as_posix(),
        REDIS_URL="",
        QDRANT_URL="",
        PROVIDER="extractive",
        ORIGIN="http://localhost:5173",
        SECURE_COOKIE="false",
    )
    sys.path.insert(0, "backend")
    subprocess.run(
        [sys.executable, "-m", "alembic", "-c", "backend/alembic.ini", "upgrade", "head"],
        check=True,
    )
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, access_log=False)
