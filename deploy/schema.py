"""Generate a private PostgreSQL schema from the current application models."""

from pathlib import Path

from app.db import Base
from sqlalchemy.dialects.postgresql import dialect
from sqlalchemy.schema import CreateIndex, CreateTable

sql = [
    """BEGIN;
CREATE SCHEMA IF NOT EXISTS extensions;
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions;
CREATE SCHEMA documind;
REVOKE ALL ON SCHEMA documind FROM PUBLIC, anon, authenticated;
SET LOCAL search_path = documind, pg_catalog;"""
]
for table in Base.metadata.sorted_tables:
    for item in [
        CreateTable(table),
        *(CreateIndex(i) for i in sorted(table.indexes, key=lambda i: i.name)),
    ]:
        sql.append(
            "\n".join(
                line.rstrip() for line in str(item.compile(dialect=dialect())).strip().splitlines()
            )
            + ";"
        )
sql.append("""
CREATE TABLE documind.vectors (
    chunk_id varchar PRIMARY KEY REFERENCES documind.document_chunks(id) ON DELETE CASCADE,
    embedding extensions.vector(384) NOT NULL
);
REVOKE ALL ON ALL TABLES IN SCHEMA documind FROM PUBLIC, anon, authenticated;
INSERT INTO storage.buckets (id,name,public,file_size_limit)
VALUES ('documind','documind',false,4000000);
COMMIT;""")
Path("deploy/schema.sql").write_text("\n".join(sql) + "\n", encoding="utf8")
