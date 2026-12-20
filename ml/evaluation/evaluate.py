"""Small end-to-end retrieval experiment using real embeddings and an isolated index."""

import json
import os
import tempfile
import time
from pathlib import Path

folder = Path(__file__).parent
tmp = tempfile.TemporaryDirectory()
os.environ.update(
    DATA_DIR=tmp.name, DATABASE_URL="sqlite://", PROVIDER="extractive", QDRANT_URL="", REDIS_URL=""
)
from app.config import cfg
from app.db import Base, Chunk, Doc, Page, Session, User, engine
from app.rag.answers import answer, unknown
from app.rag.index import client, index, retrieve


def evaluate():
    rows = json.loads((folder / "questions.json").read_text())
    Base.metadata.create_all(engine)
    with Session() as s:
        u = User(email="demo@example.org", name="Demo", password="disabled")
        s.add(u)
        s.flush()
        for i, (_, _, text) in enumerate(rows):
            doc = Doc(
                user_id=u.id,
                name=f"Example {i}",
                size=len(text),
                ext=".txt",
                category="Other",
                status="Completed",
            )
            s.add(doc)
            s.flush()
            page = Page(doc_id=doc.id, number=1, text=text, ocr=False)
            s.add(page)
            s.flush()
            chunk = Chunk(page_id=page.id, text=text, position=0)
            s.add(chunk)
            s.flush()
            index(doc, [(chunk, 1)])
        s.commit()
        report = {
            "model": cfg.embedding_model,
            "revision": cfg.embedding_revision,
            "provider": cfg.provider,
            "questions": len(rows),
        }
        for mode in ["keyword", "semantic", "hybrid"]:
            results = []
            start = time.perf_counter()
            for q, expected, source in rows:
                hits = retrieve(s, u, q, [], mode=mode, k=3)
                rank = next((i for i, r in enumerate(hits, 1) if r["excerpt"] == source), 0)
                response, refs, _ = answer(q, hits)
                first = response.splitlines()
                claim = next((entry for entry in first if "[1]" in entry), "")
                results.append(
                    [
                        bool(rank),
                        1 / rank if rank else 0,
                        expected in claim,
                        bool(refs and all(r["excerpt"] in response for r in refs)),
                        bool(refs and refs[0]["excerpt"] == source),
                    ]
                )
            report[mode] = dict(
                zip(
                    [
                        "recall_at_3",
                        "mrr_at_3",
                        "first_claim_contains_answer",
                        "quotes_present",
                        "first_citation_correct",
                    ],
                    [sum(col) / len(rows) for col in zip(*results)],
                )
            )
            report[mode]["seconds"] = time.perf_counter() - start
        q = "What color are the moons of Neptune?"
        report["unrelated_refused"] = answer(q, retrieve(s, u, q, []))[0] == unknown
        print(report)
        (folder / "results.json").write_text(json.dumps(report, indent=2))
    client().close()
    engine.dispose()


if __name__ == "__main__":
    evaluate()
