"""Exercise only synthetic, unique owner IDs in an isolated local Qdrant instance."""

from types import SimpleNamespace

from app.config import cfg
from app.db import uid
from app.rag.index import client, collection, embed, erase, index, rename_vectors, scope


def check():
    assert cfg.qdrant_url == "http://127.0.0.1:16339"
    docs = [
        SimpleNamespace(name="Synthetic", user_id=uid(), id=uid(), category="Invoice")
        for _ in range(2)
    ]
    ids = [d.id for d in docs]
    try:
        for doc in docs:
            index(doc, [(SimpleNamespace(id=uid(), text="Invoice balance INR 210"), 1)])

        def query():
            return (
                client()
                .query_points(
                    collection,
                    query=embed(["Invoice total"])[0],
                    query_filter=scope(docs[0].user_id, ids),
                    with_payload=True,
                )
                .points
            )

        assert len(query()) == 1
        docs[0].name = "Renamed"
        rename_vectors(docs[0])
        assert query()[0].payload["document_name"] == "Renamed"
        erase(docs[0])
        assert not query()
        print("Verified remote Qdrant upsert, user scope, rename and deletion.")
    finally:
        for doc in docs:
            erase(doc)
        client().close()


if __name__ == "__main__":
    check()
