"""Single-process laptop server for the compiled React app and API."""

import sys
from pathlib import Path

import uvicorn
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

sys.path.insert(0, "backend")


def serve():
    from app.main import app

    root = Path("frontend/dist")
    app.mount("/assets", StaticFiles(directory=root / "assets"), name="assets")

    @app.get("/mark.svg", include_in_schema=False)
    def icon():
        return FileResponse(root / "mark.svg")

    @app.get("/", include_in_schema=False)
    @app.get("/login", include_in_schema=False)
    @app.get("/register", include_in_schema=False)
    @app.get("/forgot", include_in_schema=False)
    @app.get("/reset", include_in_schema=False)
    @app.get("/app", include_in_schema=False)
    @app.get("/app/{rest:path}", include_in_schema=False)
    def frontend():
        return FileResponse(root / "index.html", headers={"Cache-Control": "no-store"})

    uvicorn.run(app, host="127.0.0.1", port=5173, access_log=False)


if __name__ == "__main__":
    serve()
