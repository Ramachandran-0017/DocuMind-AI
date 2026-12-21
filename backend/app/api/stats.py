import json
from collections import Counter
from datetime import timedelta

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select

from ..config import cfg
from ..db import Audit, Chat, Doc, Job, Usage, User, engine, now, public
from ..rag.index import client, mutex
from ..services.classifier import load
from .auth import DB, Admin, Owner, revoke
from .documents import info

router = APIRouter(tags=["Analytics"])


def usage(s, owner=None):
    stmt = select(Usage.action, func.count(), func.sum(Usage.tokens)).group_by(Usage.action)
    if owner:
        stmt = stmt.where(Usage.user_id == owner)
    return [{"action": a, "count": n, "tokens": t} for a, n, t in s.execute(stmt)]


@router.get("/analytics/ai-usage")
def ai_usage(s: DB, user: Owner):
    return usage(s, user.id)


def metrics(s, owner=None):
    where = [Doc.status != "Deleting"]
    if owner:
        where.append(Doc.user_id == owner)

    def group(field):
        return dict(s.execute(select(field, func.count()).where(*where).group_by(field)).all())

    categories = group(Doc.category)
    categories.pop(None, None)
    statuses = group(Doc.status)
    pages, seconds = s.execute(
        select(func.sum(Doc.pages), func.avg(Doc.seconds)).where(*where)
    ).one()
    total = sum(statuses.values())
    return dict(
        total=total,
        completed=statuses.get("Completed", 0),
        failed=statuses.get("Failed", 0),
        pending=sum(statuses.get(st, 0) for st in ["Uploaded", "Queued", "Processing"]),
        categories=categories,
        pages=pages or 0,
        seconds=round(seconds or 0, 2),
        usage=usage(s, owner),
    )


@router.get("/analytics/dashboard")
@router.get("/analytics/documents")
def dashboard(s: DB, user: Owner):
    today = now().date()
    dates = [(today - timedelta(days=i)).isoformat() for i in reversed(range(14))]
    where = [Doc.user_id == user.id, Doc.status != "Deleting"]
    counts = Counter(
        t.date().isoformat()
        for t in s.scalars(
            select(Doc.created_at).where(*where, Doc.created_at >= now() - timedelta(days=14))
        )
    )
    return {
        **metrics(s, user.id),
        "conversations": s.scalar(select(func.count(Chat.id)).where(Chat.user_id == user.id)),
        "recent": [
            info(d)
            for d in s.scalars(select(Doc).where(*where).order_by(Doc.created_at.desc()).limit(5))
        ],
        "activity": [dict(day=d, uploads=counts[d]) for d in dates],
    }


@router.get("/analytics/ml-models")
def models(user: Owner):
    report = load()[1]
    history = []
    for p in sorted(cfg.model_dir.glob("2*.json"), reverse=True):
        data = json.loads(p.read_text())
        history.append({"version": data["version"], "test": data["test"]})
    return {**report, "history": history}


@router.get("/settings")
def settings(user: Owner):
    return dict(
        provider=cfg.provider,
        model=cfg.llm_model or "Local extractive",
        configured=bool(
            {
                "openai": cfg.openai_api_key,
                "gemini": cfg.gemini_api_key,
                "ollama": cfg.ollama_url,
                "extractive": True,
            }[cfg.provider]
        ),
        embedding=cfg.embedding_model,
        queue="Celery" if cfg.redis_url else "Local background",
        max_bytes=cfg.max_bytes,
    )


def health():
    state = {"database": "online", "queue": "local", "vectors": "offline"}
    try:
        if cfg.supabase_url:
            with engine.connect() as conn:
                conn.exec_driver_sql("select 1 from documind.vectors limit 1")
        else:
            with mutex:
                client().get_collections()
        state["vectors"] = "online"
    except Exception:
        pass
    if cfg.redis_url:
        from redis import Redis

        try:
            r = Redis.from_url(cfg.redis_url, socket_timeout=1)
            if not r.get("dm:health"):
                r.ping()
                r.setex("dm:health", 15, "ok")
            state["queue"] = "online"
        except Exception:
            state["queue"] = "offline"
    return state


@router.get("/admin")
def overview(s: DB, user: Admin, page: int = Query(1, ge=1)):
    return {
        **metrics(s),
        "health": health(),
        "version": load()[1]["version"],
        "users": [
            public(u, "name", "email", "active", "admin")
            for u in s.scalars(
                select(User).order_by(User.created_at).offset((page - 1) * 50).limit(50)
            )
        ],
        "logs": [
            public(a, "action")
            for a in s.scalars(select(Audit).order_by(Audit.created_at.desc()).limit(50))
        ],
        "failures": [
            public(j, "detail", "doc_id")
            for j in s.scalars(
                select(Job).where(Job.status == "Failed").order_by(Job.created_at.desc()).limit(30)
            )
        ],
    }


class Access(BaseModel):
    active: bool
    admin: bool


@router.patch("/admin/users/{key}")
def access(key: str, data: Access, s: DB, user: Admin):
    target = s.get(User, key)
    if not target or user.id == key:
        raise HTTPException(409, "Select a different account")
    target.active = data.active
    target.admin = data.admin
    revoke(s, target)
    s.add(Audit(user_id=user.id, action="User permissions updated"))
    s.commit()
    return {"ok": True}
