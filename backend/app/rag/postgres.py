"""Transactional, owner-scoped pgvector storage."""

import json

from sqlalchemy import text


def store(session, rows, embed):
    for offset in range(0, len(rows), 32):
        batch = rows[offset : offset + 32]
        vectors = embed([chunk.text for chunk, _ in batch])
        session.execute(
            text(
                "INSERT INTO documind.vectors (chunk_id, embedding) "
                "VALUES (:id, CAST(:vector AS extensions.vector))"
            ),
            [
                {"id": item.id, "vector": json.dumps(vector)}
                for (item, _), vector in zip(batch, vectors, strict=True)
            ],
        )


def nearest(session, owner, ids, category, vector, limit):
    sql = text("""
        SELECT v.chunk_id, v.embedding OPERATOR(extensions.<=>)
               CAST(:query AS extensions.vector) AS distance
          FROM documind.vectors v
          JOIN documind.document_chunks c ON c.id = v.chunk_id
          JOIN documind.document_pages p ON p.id = c.page_id
          JOIN documind.documents d ON d.id = p.doc_id
         WHERE d.user_id = :owner AND d.id = ANY(CAST(:ids AS varchar[]))
           AND d.status = 'Completed' AND (:category = '' OR d.category = :category)
         ORDER BY distance LIMIT :limit
    """)
    rows = session.execute(
        sql, dict(owner=owner, ids=ids, category=category, query=json.dumps(vector), limit=limit)
    )
    return {key: max(0, min(1, 1 - distance)) for key, distance in rows if distance is not None}
