"""Serve the React client and FastAPI under one HTTPS origin."""

from pathlib import Path

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .main import app

dist = Path("frontend/dist")
app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")


@app.get("/mark.svg", include_in_schema=False)
def icon():
    return FileResponse(dist / "mark.svg")


@app.get("/", include_in_schema=False)
@app.get("/login", include_in_schema=False)
@app.get("/register", include_in_schema=False)
@app.get("/reset", include_in_schema=False)
@app.get("/forgot", include_in_schema=False)
@app.get("/app", include_in_schema=False)
@app.get("/app/{path:path}", include_in_schema=False)
def web():
    return FileResponse(dist / "index.html", headers={"Cache-Control": "no-cache"})
