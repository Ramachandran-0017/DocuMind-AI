import json
import logging
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from .api import analysis, auth, chat, documents, stats
from .config import cfg
from .db import engine


@asynccontextmanager
async def lifespan(app):
    from .rag.index import client
    from .workers import recover

    with ThreadPoolExecutor(max_workers=1) as pool:
        if not cfg.redis_url and not cfg.supabase_url:
            pool.submit(recover.run)
        yield
    if client.cache_info().currsize:
        client().close()
        client.cache_clear()
    engine.dispose()


app = FastAPI(title="DocuMind AI", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[cfg.origin],
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    allow_credentials=True,
)
for module in (auth, documents, chat, analysis, stats):
    app.include_router(module.router, prefix="/api/v1")


@app.exception_handler(RequestValidationError)
async def validation(request: Request, exc):
    return JSONResponse(
        {"detail": "Invalid " + ", ".join(str(e["loc"][-1]) for e in exc.errors() if e["loc"])}, 422
    )


@app.exception_handler(Exception)
async def failure(request: Request, exc):
    logging.error(json.dumps({"event": "request_failed", "type": type(exc).__name__}))
    return JSONResponse({"detail": "Could not complete request"}, 500)


@app.get("/api/v1/health")
def health():
    return {"status": "ok"}


@app.get("/api/v1/ready")
def ready():
    with engine.connect() as c:
        c.execute(
            text(
                "select 1 from documind.users limit 1"
                if cfg.supabase_url
                else "select 1 from users limit 1"
            )
        )
    from .services.classifier import load

    load()
    if "offline" in stats.health().values():
        return JSONResponse({"status": "unavailable"}, 503)
    return {"status": "ready"}
