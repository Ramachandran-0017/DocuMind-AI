from datetime import UTC, datetime
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import (
    JSON,
    CheckConstraint,
    ForeignKey,
    UniqueConstraint,
    create_engine,
    event,
    select,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, sessionmaker
from sqlalchemy.orm import mapped_column as col

from .config import cfg


def now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def uid() -> str:
    return str(uuid4())


class Base(DeclarativeBase):
    id: Mapped[str] = col(primary_key=True, default=uid)
    created_at: Mapped[datetime] = col(default=now, index=True)
    updated_at: Mapped[datetime] = col(default=now, onupdate=now)


def ref(table: str, **kwargs):
    return col(ForeignKey(table + ".id", ondelete="CASCADE"), index=True, **kwargs)


class User(Base):
    __tablename__ = "users"
    email: Mapped[str] = col(unique=True)
    name: Mapped[str]
    password: Mapped[str]
    admin: Mapped[bool] = col(default=False)
    active: Mapped[bool] = col(default=True)
    epoch: Mapped[int] = col(default=0)
    ocr: Mapped[bool] = col(default=True)
    summarize: Mapped[bool] = col(default=True)


class Token(Base):
    __tablename__ = "refresh_tokens"
    user_id: Mapped[str] = ref("users")
    digest: Mapped[str] = col(unique=True)
    kind: Mapped[str]
    expires: Mapped[datetime]
    revoked: Mapped[bool] = col(default=False)


class Doc(Base):
    __tablename__ = "documents"
    __table_args__ = (
        CheckConstraint(
            "status in ('Uploaded','Queued','Processing','Completed','Failed','Deleting')"
        ),
    )
    user_id: Mapped[str] = ref("users")
    name: Mapped[str]
    ext: Mapped[str]
    size: Mapped[int]
    status: Mapped[str] = col(default="Uploaded", index=True)
    category: Mapped[str | None] = col(index=True)
    pages: Mapped[int] = col(default=0)
    summary: Mapped[str | None]
    error: Mapped[str | None]
    seconds: Mapped[float | None]


class Page(Base):
    __tablename__ = "document_pages"
    __table_args__ = (UniqueConstraint("doc_id", "number"),)
    doc_id: Mapped[str] = ref("documents")
    number: Mapped[int]
    text: Mapped[str]
    ocr: Mapped[bool]


class Chunk(Base):
    __tablename__ = "document_chunks"
    page_id: Mapped[str] = ref("document_pages")
    text: Mapped[str]
    position: Mapped[int]


class Job(Base):
    __tablename__ = "document_processing_jobs"
    doc_id: Mapped[str] = ref("documents")
    status: Mapped[str]
    detail: Mapped[str] = col(default="")


class Model(Base):
    __tablename__ = "ml_model_versions"
    version: Mapped[str] = col(unique=True)
    metrics: Mapped[dict] = col(JSON)


class Prediction(Base):
    __tablename__ = "document_classifications"
    doc_id: Mapped[str] = ref("documents", unique=True)
    model_id: Mapped[str] = col(ForeignKey("ml_model_versions.id"))
    label: Mapped[str]
    score: Mapped[float]


class Fields(Base):
    __tablename__ = "extracted_data"
    doc_id: Mapped[str] = ref("documents", unique=True)
    values: Mapped[dict] = col(JSON)


class Chat(Base):
    __tablename__ = "conversations"
    user_id: Mapped[str] = ref("users")
    title: Mapped[str]
    selection: Mapped[list] = col(JSON)


class Message(Base):
    __tablename__ = "messages"
    chat_id: Mapped[str] = ref("conversations")
    role: Mapped[str]
    text: Mapped[str]


class Citation(Base):
    __tablename__ = "message_citations"
    message_id: Mapped[str] = ref("messages")
    chunk_id: Mapped[str] = ref("document_chunks")
    number: Mapped[int]
    excerpt: Mapped[str]


class Usage(Base):
    __tablename__ = "ai_usage_logs"
    user_id: Mapped[str] = ref("users")
    action: Mapped[str]
    provider: Mapped[str]
    tokens: Mapped[int | None]


class Audit(Base):
    __tablename__ = "audit_logs"
    user_id: Mapped[str] = ref("users")
    action: Mapped[str]


engine = create_engine(
    cfg.database_url,
    pool_pre_ping=True,
    **(
        {"connect_args": {"check_same_thread": False, "timeout": 30}}
        if cfg.database_url.startswith("sqlite")
        else {
            "pool_size": 1,
            "max_overflow": 1,
            "connect_args": {"prepare_threshold": None, "sslmode": "require"},
            "execution_options": {"schema_translate_map": {None: "documind"}},
        }
        if cfg.supabase_url
        else {"pool_size": 5, "max_overflow": 5}
    ),
)
if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def foreign_keys(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")


Session = sessionmaker(engine, expire_on_commit=False)


def db():
    with Session() as session:
        yield session


def owned(s, model, key, user):
    obj = s.scalar(select(model).where(model.id == key, model.user_id == user.id))
    if not obj or getattr(obj, "status", "") == "Deleting":
        raise HTTPException(404, "Record not found")
    return obj


def public(record, *keys):
    return {k: getattr(record, k) for k in ("id", "created_at", *keys)}
