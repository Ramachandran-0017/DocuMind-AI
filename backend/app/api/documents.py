from pathlib import Path
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from ..config import cfg, files
from ..db import Audit, Doc, Fields, Job, Page, Prediction, owned, public, uid
from ..services import objects
from ..services.parser import TYPES, validate
from ..workers import remove, schedule
from .auth import DB, Owner, verify

router = APIRouter(tags=["Documents"])


class Rename(BaseModel):
    name: str = Field(min_length=1, max_length=175, pattern=r"^[^/\\:\x00-\x1f]+$")


class Confirm(BaseModel):
    password: str


def info(doc):
    return public(doc, "name", "ext", "size", "status", "category", "pages", "error", "seconds")


@router.post("/documents/upload", status_code=202)
def upload(file: UploadFile, user: Owner, s: DB, tasks: BackgroundTasks):
    data = file.file.read(cfg.max_bytes + 1)
    if len(data) > cfg.max_bytes:
        raise HTTPException(413, "File too large")
    try:
        ext = validate(file.filename or "", data, cfg.max_bytes)
    except ValueError as e:
        raise HTTPException(422, str(e)) from None
    doc = Doc(id=uid(), name=file.filename, user_id=user.id, ext=ext, size=len(data))
    try:
        objects.put(doc, data)
        s.add(doc)
        s.flush()
        s.add(Job(doc_id=doc.id, status="Uploaded"))
        s.add(Audit(user_id=user.id, action="File uploaded"))
        schedule(s, doc, tasks)
    except Exception:
        s.rollback()
        if not s.get(Doc, doc.id):
            objects.discard(doc)
        raise
    return info(doc)


@router.get("/documents")
def listing(
    s: DB,
    user: Owner,
    q: str = "",
    category: str = "",
    status: str = "",
    sort: Literal["recent", "oldest", "name", "size"] = "recent",
    page: int = Query(1, ge=1),
    size: int = Query(12, ge=1, le=100),
):
    stmt = select(Doc).where(Doc.user_id == user.id, Doc.status != "Deleting")
    if q:
        stmt = stmt.where(Doc.name.icontains(q, autoescape=True))
    if category:
        stmt = stmt.where(Doc.category == category)
    if status:
        stmt = stmt.where(Doc.status == status)
    order = {
        "recent": Doc.created_at.desc(),
        "oldest": Doc.created_at,
        "name": Doc.name,
        "size": Doc.size.desc(),
    }[sort]
    return {
        "total": s.scalar(select(func.count()).select_from(stmt.subquery())),
        "items": [
            info(d)
            for d in s.scalars(stmt.order_by(order, Doc.id).offset((page - 1) * size).limit(size))
        ],
    }


@router.get("/documents/{key}")
def details(key: str, user: Owner, s: DB):
    d = owned(s, Doc, key, user)
    prediction = s.scalar(select(Prediction).where(Prediction.doc_id == key))
    return {
        **info(d),
        "summary": d.summary,
        "fields": s.scalar(select(Fields.values).where(Fields.doc_id == key)),
        "score": prediction.score if prediction else None,
        "history": [
            public(j, "status", "detail")
            for j in s.scalars(select(Job).where(Job.doc_id == key).order_by(Job.created_at))
        ],
        "related": [
            info(x)
            for x in s.scalars(
                select(Doc)
                .where(
                    Doc.user_id == user.id,
                    Doc.id != key,
                    Doc.status == "Completed",
                    Doc.category == d.category,
                )
                .limit(5)
            )
        ],
    }


@router.get("/documents/{key}/status")
def status(key: str, user: Owner, s: DB):
    return info(owned(s, Doc, key, user))


@router.get("/documents/{key}/text")
def text(key: str, user: Owner, s: DB):
    owned(s, Doc, key, user)
    return [
        public(p, "number", "text", "ocr")
        for p in s.scalars(select(Page).where(Page.doc_id == key).order_by(Page.number))
    ]


@router.get("/documents/{key}/download")
def download(key: str, user: Owner, s: DB):
    d = owned(s, Doc, key, user)
    if cfg.supabase_url:
        from urllib.parse import quote

        from fastapi import Response

        return Response(
            objects.request("GET", d),
            media_type=TYPES[d.ext],
            headers={
                "Content-Disposition": "attachment; filename*=UTF-8''" + quote(d.name, safe=""),
                "Cache-Control": "private, no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )
    return FileResponse(
        files / d.id,
        media_type=TYPES[d.ext],
        filename=d.name,
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.patch("/documents/{key}")
def rename(key: str, data: Rename, user: Owner, s: DB):
    d = owned(s, Doc, key, user)
    d.name = data.name if Path(data.name).suffix.lower() == d.ext else data.name + d.ext
    if d.status == "Completed":
        from ..rag.index import rename_vectors

        rename_vectors(d)
    s.commit()
    return info(d)


@router.post("/documents/{key}/reprocess", status_code=202)
def retry(key: str, user: Owner, s: DB, tasks: BackgroundTasks):
    d = owned(s, Doc, key, user)
    if d.status != "Failed":
        raise HTTPException(409, "Only failed documents can be retried")
    schedule(s, d, tasks)
    return info(d)


@router.delete("/documents/{key}")
def delete_doc(key: str, user: Owner, s: DB):
    remove(s, owned(s, Doc, key, user))
    return {"ok": True}


@router.delete("/auth/me")
def delete_account(data: Confirm, user: Owner, s: DB):
    verify(user, data.password)
    documents = list(s.scalars(select(Doc).where(Doc.user_id == user.id).with_for_update()))
    if any(d.status == "Processing" for d in documents):
        raise HTTPException(409, "Wait for active processing to finish")
    for d in documents:
        d.status = "Deleting"
    s.commit()
    for d in documents:
        remove(s, d)
    s.delete(user)
    s.commit()
    return {"ok": True}
