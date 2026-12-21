"""Import a quiescent Railway volume into a fresh DocuMind Supabase project.

Run with the Vercel environment on a trusted machine with the mounted volume.
The source is opened read-only. Existing sessions are deliberately invalidated.
"""

# isort: off
import hashlib
from pathlib import Path
from types import SimpleNamespace

from sqlalchemy import create_engine, func, select, text
from sqlalchemy.orm import Session

from api.index import app  # noqa: F401, I001

from app.db import Base, Chunk, Doc, Token, engine  # noqa: E402, I001
from app.rag.index import embed  # noqa: E402
from app.rag.postgres import store  # noqa: E402
from app.services import objects  # noqa: E402


def copy_records(src, dst, directory):
    tables = [t for t in Base.metadata.sorted_tables if t is not Token.__table__]
    if any(dst.scalar(select(func.count()).select_from(t)) for t in tables):
        raise RuntimeError("Destination must be empty")
    if src.scalar(select(Doc.id).where(Doc.status.not_in(["Completed", "Failed"])).limit(1)):
        raise RuntimeError("Wait for all source jobs to finish")
    for table in tables:
        for batch in src.execute(select(table)).mappings().partitions(100):
            dst.execute(table.insert(), [dict(row) for row in batch])
        count = select(func.count()).select_from(table)
        if src.scalar(count) != dst.scalar(count):
            raise RuntimeError("Record count mismatch")
    for doc in dst.scalars(select(Doc)):
        path = directory / "files" / doc.id
        if path.resolve().parent != (directory / "files").resolve() or path.is_symlink():
            raise RuntimeError("Unexpected file path")
        data = path.read_bytes()
        if len(data) != doc.size:
            raise RuntimeError("Original size mismatch")
        objects.put(doc, data)
        yield SimpleNamespace(id=doc.id, user_id=doc.user_id)
        if hashlib.sha256(objects.request("GET", doc)).digest() != hashlib.sha256(data).digest():
            raise RuntimeError("Storage verification failed")
    for batch in dst.scalars(select(Chunk)).partitions(32):
        store(dst, [(chunk, None) for chunk in batch], embed)
    if dst.scalar(select(func.count()).select_from(Chunk)) != dst.scalar(
        text("SELECT count(*) FROM documind.vectors")
    ):
        raise RuntimeError("Vector count mismatch")


def migrate(source, directory):
    uploaded = []
    with Session(source) as src, Session(engine) as dst:
        try:
            for obj in copy_records(src, dst, directory):
                uploaded.append(obj)
        except Exception:
            dst.rollback()
            for obj in uploaded:
                objects.discard(obj)
            raise
        # Never remove verified objects on an ambiguous commit/network failure.
        dst.commit()
    print("Verified records, vectors and", len(uploaded), "original files")


if __name__ == "__main__":
    folder = Path("/data")
    if not (folder / "documind.db").is_file():
        raise SystemExit("Mount the frozen source volume at /data")
    migrate(create_engine("sqlite:///file:/data/documind.db?mode=ro&uri=true"), folder)
