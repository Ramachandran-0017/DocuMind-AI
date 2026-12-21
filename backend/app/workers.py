import json
import logging
import time
from datetime import timedelta
from threading import Lock

from celery import Celery
from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from .config import cfg
from .db import (
    Audit,
    Chunk,
    Doc,
    Fields,
    Job,
    Model,
    Page,
    Prediction,
    Session,
    Usage,
    User,
    now,
    uid,
)
from .rag.answers import summarize
from .rag.index import chunks, erase, index
from .services import objects
from .services.classifier import classify
from .services.fields import extract_fields
from .services.parser import extract

celery = Celery("documind", broker=cfg.redis_url or "memory://")
celery.conf.update(
    task_ignore_result=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_soft_time_limit=270,
    task_time_limit=300,
    broker_transport_options={"max_retries": 1},
    beat_schedule={"recover": {"task": "documind.recover", "schedule": 120.0}},
)
local_lock = Lock()


def schedule(s, doc, tasks):
    doc.status = "Queued"
    doc.error = None
    s.add(Job(doc_id=doc.id, status="Queued"))
    s.commit()
    if cfg.supabase_url:
        dispatch(doc.id)
        s.refresh(doc)
    else:
        tasks.add_task(dispatch, doc.id)


def dispatch(key):
    if cfg.redis_url:
        process.delay(key)
    else:
        with local_lock:
            process.run(key)


def model_row(s, report):
    def lookup():
        return s.scalar(select(Model).where(Model.version == report["version"]))

    row = lookup()
    if row:
        return row
    try:
        with s.begin_nested():
            row = Model(version=report["version"], metrics=report)
            s.add(row)
            s.flush()
        return row
    except IntegrityError:
        return lookup()


@celery.task(bind=True, max_retries=2)
def process(self, key):
    with Session() as s:
        if not s.execute(
            update(Doc).where(Doc.id == key, Doc.status == "Queued").values(status="Processing")
        ).rowcount:
            return
        s.add(Job(doc_id=key, status="Processing"))
        s.commit()
        start = time.perf_counter()
        d = s.get(Doc, key)
        try:
            user = s.get(User, d.user_id)
            with objects.local_copy(d) as path:
                pages = extract(path, d.ext, cfg.max_pages, user.ocr)
            text = "\n".join(t for t, _ in pages)
            label, score, report = classify(text)
            d.category = label
            values, tokens = extract_fields(label, text)
            s.add(Usage(user_id=d.user_id, action="extract", provider=cfg.provider, tokens=tokens))
            if user.summarize:
                d.summary, tokens = summarize(text)
                s.add(
                    Usage(user_id=d.user_id, action="summary", provider=cfg.provider, tokens=tokens)
                )
            rows = []
            page_records = []
            for i, (t, o) in enumerate(pages, 1):
                p = Page(id=uid(), doc_id=key, number=i, text=t, ocr=o)
                page_records.append(p)
                rows.extend(
                    (Chunk(id=uid(), page_id=p.id, text=part, position=pos), i)
                    for pos, part in chunks(t)
                )
            if not cfg.supabase_url:
                index(d, rows)
            model = model_row(s, report)
            s.add_all(page_records)
            s.flush()
            s.add_all([c for c, _ in rows])
            if cfg.supabase_url:
                from .rag.index import embed
                from .rag.postgres import store

                s.flush()
                store(s, rows, embed)
            s.add(Prediction(doc_id=key, model_id=model.id, label=label, score=score))
            s.add(Fields(doc_id=key, values=values))
            d.pages = len(pages)
            d.seconds = time.perf_counter() - start
            d.status = "Completed"
            s.add(Job(doc_id=key, status=d.status))
            s.add(Audit(user_id=d.user_id, action="Processing completed"))
            s.commit()
            logging.info(
                json.dumps({"event": "classified", "label": label, "version": report["version"]})
            )
        except Exception as err:
            s.rollback()
            d = s.get(Doc, key)
            if not d:
                return
            retry = (
                bool(cfg.redis_url) and self.request.retries < 2 and not isinstance(err, ValueError)
            )
            d.status = "Queued" if retry else "Failed"
            d.error = "Processing failed. Check file, OCR, model and provider settings."
            logging.warning(json.dumps({"event": "processing_failed", "type": type(err).__name__}))
            s.add(Job(doc_id=key, status=d.status, detail=type(err).__name__))
            s.add(Audit(user_id=d.user_id, action="Processing failed"))
            s.commit()
            if retry:
                raise self.retry(countdown=10 * (self.request.retries + 1)) from None


def remove(s, d):
    if not s.execute(
        update(Doc).where(Doc.id == d.id, Doc.status != "Processing").values(status="Deleting")
    ).rowcount:
        raise HTTPException(409, "Processing in progress")
    s.commit()
    erase(d)
    objects.discard(d)
    s.delete(d)
    s.commit()


@celery.task(name="documind.recover")
def recover():
    with Session() as s:
        for d in list(
            s.scalars(select(Doc).where(Doc.status.in_(["Deleting", "Queued", "Processing"])))
        ):
            if d.status == "Deleting":
                remove(s, d)
            elif d.status == "Queued":
                dispatch(d.id)
            elif not cfg.redis_url or d.updated_at < now() - timedelta(minutes=10):
                d.status = "Failed"
                d.error = "Worker interrupted. Retry processing."
                s.add(Job(doc_id=d.id, status="Failed", detail="Timeout"))
                s.commit()
