import hashlib
import re
import threading
from functools import lru_cache

from sqlalchemy import select

from ..config import cfg
from ..db import Chunk, Doc, Page

mutex = threading.RLock()
collection = (
    "passages_"
    + hashlib.sha256((cfg.embedding_model + cfg.embedding_revision).encode()).hexdigest()[:12]
)


def chunks(text: str):
    for pos in range(0, len(text), cfg.chunk_size - cfg.overlap):
        fragment = text[pos : pos + cfg.chunk_size].strip()
        if fragment:
            yield pos, fragment
        if pos + cfg.chunk_size >= len(text):
            break


@lru_cache
def encoder():
    if cfg.embedding_model == "compact":
        from pathlib import Path

        from .compact import CompactEncoder

        return CompactEncoder(
            Path(__file__).resolve().parents[3] / "deploy" if cfg.supabase_url else Path("encoder")
        )
    if cfg.embedding_model == "lexical":
        from sklearn.feature_extraction.text import HashingVectorizer

        return HashingVectorizer(n_features=1024, alternate_sign=False)
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(
        cfg.embedding_model, revision=cfg.embedding_revision, device="cpu", trust_remote_code=False
    )


def embed(texts):
    with mutex:
        model = encoder()
        if cfg.embedding_model == "compact":
            return model.encode(texts)
        if cfg.embedding_model == "lexical":
            return model.transform(texts).toarray().tolist()
        return model.encode(
            texts, normalize_embeddings=True, batch_size=16, show_progress_bar=False
        ).tolist()


@lru_cache
def client():
    from qdrant_client import QdrantClient

    return (
        QdrantClient(url=cfg.qdrant_url, timeout=15)
        if cfg.qdrant_url
        else QdrantClient(path=str(cfg.data_dir / "vectors"))
    )


def scope(owner, ids, category=""):
    from qdrant_client import models as m

    conditions = [
        m.FieldCondition(key="user_id", match=m.MatchValue(value=owner)),
        m.FieldCondition(key="document_id", match=m.MatchAny(any=ids)),
    ]
    if category:
        conditions.append(m.FieldCondition(key="category", match=m.MatchValue(value=category)))
    return m.Filter(must=conditions)


def erase(doc):
    if cfg.supabase_url:
        return
    from qdrant_client import models as m

    with mutex:
        c = client()
        if c.collection_exists(collection):
            c.delete(
                collection,
                points_selector=m.FilterSelector(filter=scope(doc.user_id, [doc.id])),
                wait=True,
            )


def rename_vectors(doc):
    if cfg.supabase_url:
        return
    with mutex:
        c = client()
        if c.collection_exists(collection):
            c.set_payload(
                collection,
                payload={"document_name": doc.name},
                points=scope(doc.user_id, [doc.id]),
                wait=True,
            )


def index(doc, rows):
    from qdrant_client import models as m

    erase(doc)
    for start in range(0, len(rows), 64):
        batch = rows[start : start + 64]
        vectors = embed([chunk.text for chunk, _ in batch])
        with mutex:
            c = client()
            if not c.collection_exists(collection):
                try:
                    c.create_collection(
                        collection,
                        vectors_config=m.VectorParams(
                            size=len(vectors[0]), distance=m.Distance.COSINE
                        ),
                    )
                except Exception:
                    if not c.collection_exists(collection):
                        raise
                if cfg.qdrant_url:
                    for k in ("user_id", "document_id", "category"):
                        c.create_payload_index(
                            collection, k, field_schema=m.PayloadSchemaType.KEYWORD
                        )
            c.upsert(
                collection,
                points=[
                    m.PointStruct(
                        id=chunk.id,
                        vector=v,
                        payload=dict(
                            user_id=doc.user_id,
                            document_id=doc.id,
                            document_name=doc.name,
                            page=number,
                            chunk_id=chunk.id,
                            text=chunk.text,
                            category=doc.category,
                            embedding_model=cfg.embedding_model + "@" + cfg.embedding_revision,
                        ),
                    )
                    for (chunk, number), v in zip(batch, vectors, strict=True)
                ],
                wait=True,
            )


stop = set(
    "what when where which why how does did do about this from that have with there their them they for are who was and the please give show tell document documents can you all its has could would may".split()
)


def terms(text):
    return set(re.findall(r"\w{3,}", text.lower())) - stop


def query_vector(owner: str, query: str):
    if not cfg.redis_url:
        return embed([query])[0]
    import json

    from redis import Redis

    key = "dm:query:" + hashlib.sha256((collection + owner + query).encode()).hexdigest()
    cache = Redis.from_url(cfg.redis_url, socket_timeout=2)
    raw = cache.get(key)
    if raw:
        return json.loads(raw)
    vector = embed([query])[0]
    cache.setex(key, 120, json.dumps(vector))
    return vector


def retrieve(s, user, query, selection, category="", mode="hybrid", k=6):
    from fastapi import HTTPException

    stmt = select(Doc.id).where(Doc.user_id == user.id, Doc.status == "Completed")
    if selection:
        stmt = stmt.where(Doc.id.in_(selection))
    ids = list(s.scalars(stmt))
    if selection and set(ids) != set(selection):
        raise HTTPException(404, "Document unavailable")
    if not ids:
        return []
    keywords = terms(query)
    q = (
        select(Chunk, Page.number, Doc)
        .join(Page, Page.id == Chunk.page_id)
        .join(Doc, Doc.id == Page.doc_id)
        .where(Doc.user_id == user.id, Doc.id.in_(ids), Doc.status == "Completed")
    )
    if category:
        q = q.where(Doc.category == category)
    scores = {}
    if mode != "keyword":
        v = query_vector(user.id, query)
        if cfg.supabase_url:
            from .postgres import nearest

            scores = nearest(s, user.id, ids, category, v, k * 4)
        else:
            with mutex:
                c = client()
                if c.collection_exists(collection):
                    points = c.query_points(
                        collection,
                        query=v,
                        query_filter=scope(user.id, ids, category),
                        limit=k * 4,
                        with_payload=False,
                    ).points
                    scores = {str(p.id): max(0, min(1, p.score)) for p in points}
    if mode == "semantic":
        q = q.where(Chunk.id.in_(scores))
    elif keywords:
        from sqlalchemy import or_

        q = q.where(
            or_(
                Chunk.id.in_(scores),
                *(Chunk.text.icontains(w, autoescape=True) for w in sorted(keywords)[:32]),
            )
        )
    elif not scores:
        return []
    results = []
    for chunk, page, doc in s.execute(q):
        lexical = len(terms(chunk.text) & keywords) / max(1, len(keywords))
        similarity = scores.get(chunk.id, 0)
        score = {
            "keyword": lexical,
            "semantic": similarity,
            "hybrid": 0.65 * similarity + 0.35 * lexical,
        }[mode]
        if score > 0:
            results.append(
                dict(
                    chunk_id=chunk.id,
                    document_id=doc.id,
                    name=doc.name,
                    page=page,
                    excerpt=chunk.text,
                    score=round(score, 5),
                    semantic=similarity,
                    keyword=lexical,
                )
            )
    return sorted(results, key=lambda r: (-r["score"], r["name"], r["page"]))[:k]
