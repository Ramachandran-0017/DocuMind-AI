import csv
import io
import json
from typing import Literal

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, ValidationError
from sqlalchemy import select

from ..db import Audit, Doc, Fields, Model, Prediction, owned
from ..services.fields import schema
from .auth import DB, Owner

router = APIRouter(tags=["Analysis"])


class Target(BaseModel):
    document_id: str


class Revision(Target):
    values: dict


def ready(s, user, key):
    d = owned(s, Doc, key, user)
    if d.status != "Completed":
        raise HTTPException(409, "Processing incomplete")
    return d


@router.post("/ai/classify")
def classification(data: Target, s: DB, user: Owner):
    d = ready(s, user, data.document_id)
    p = s.scalar(select(Prediction).where(Prediction.doc_id == d.id))
    return {"category": p.label, "score": p.score, "model": s.get(Model, p.model_id).version}


@router.post("/ai/summarize")
def summary(data: Target, s: DB, user: Owner):
    d = ready(s, user, data.document_id)
    if not d.summary:
        from ..db import Page, Usage
        from ..rag.answers import summarize
        from ..services.fields import cfg

        d.summary, tokens = summarize(
            "\n".join(s.scalars(select(Page.text).where(Page.doc_id == d.id).order_by(Page.number)))
        )
        s.add(Usage(user_id=user.id, action="summary", provider=cfg.provider, tokens=tokens))
        s.commit()
    return {"summary": d.summary}


@router.post("/ai/extract")
def extraction(data: Target, s: DB, user: Owner):
    d = ready(s, user, data.document_id)
    return s.scalar(select(Fields.values).where(Fields.doc_id == d.id))


@router.patch("/ai/extract")
def correct(data: Revision, s: DB, user: Owner):
    d = ready(s, user, data.document_id)
    try:
        values = schema(d.category).model_validate(data.values).model_dump(mode="json")
    except ValidationError as e:
        raise HTTPException(422, "Invalid field: " + str(e.errors()[0]["loc"][0])) from None
    record = s.scalar(select(Fields).where(Fields.doc_id == d.id))
    record.values = values
    s.add(Audit(user_id=user.id, action="Extraction corrected"))
    s.commit()
    return values


@router.get("/documents/{key}/export/{kind}")
def export(key: str, kind: Literal["csv", "json"], s: DB, user: Owner):
    values = extraction(Target(document_id=key), s, user)
    if kind == "json":
        body = json.dumps(values, ensure_ascii=False, indent=2)
    else:
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["field", "value"])
        for k, v in values.items():
            val = json.dumps(v, ensure_ascii=False) if isinstance(v, list) else str(v or "")
            w.writerow([k, "'" + val if val.lstrip().startswith(("=", "+", "-", "@")) else val])
        body = "\ufeff" + buf.getvalue()
    return Response(
        body,
        media_type="text/csv" if kind == "csv" else "application/json",
        headers={"Content-Disposition": f'attachment; filename="fields.{kind}"'},
    )
