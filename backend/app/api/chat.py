import json
import re
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select

from ..config import cfg
from ..db import Chat, Chunk, Citation, Doc, Message, Page, Usage, owned, public
from ..rag.answers import answer
from ..rag.index import retrieve
from .auth import DB, Owner

router = APIRouter(tags=["Retrieval"])


class Search(BaseModel):
    query: str = Field(min_length=1, max_length=1200, pattern=r"\S")
    documents: list[str] = Field(default_factory=list, max_length=100)
    category: str = Field(default="", max_length=60)
    limit: int = Field(default=8, ge=1, le=30)


class Question(Search):
    conversation_id: str | None = None


class NewChat(BaseModel):
    title: str = Field(default="New conversation", min_length=1, max_length=90)


@router.post("/search/{mode}")
def search(mode: Literal["semantic", "keyword", "hybrid"], data: Search, s: DB, user: Owner):
    hits = retrieve(s, user, data.query, data.documents, data.category, mode, data.limit)
    s.add(
        Usage(
            user_id=user.id,
            action=mode,
            provider=cfg.embedding_model if mode != "keyword" else "SQL",
        )
    )
    s.commit()
    return hits


@router.get("/conversations")
def chats(s: DB, user: Owner, page: int = Query(1, ge=1)):
    return [
        public(c, "title", "selection")
        for c in s.scalars(
            select(Chat)
            .where(Chat.user_id == user.id)
            .order_by(Chat.updated_at.desc())
            .offset((page - 1) * 50)
            .limit(50)
        )
    ]


@router.post("/conversations", status_code=201)
def create(data: NewChat, s: DB, user: Owner):
    chat = Chat(user_id=user.id, title=data.title, selection=[])
    s.add(chat)
    s.commit()
    return public(chat, "title", "selection")


@router.get("/conversations/{key}")
def history(key: str, s: DB, user: Owner):
    chat = owned(s, Chat, key, user)
    messages = []
    for msg in s.scalars(
        select(Message)
        .where(Message.chat_id == key)
        .order_by(Message.created_at, Message.role.desc())
    ):
        refs = s.execute(
            select(Citation, Doc, Page.number)
            .join(Chunk, Chunk.id == Citation.chunk_id)
            .join(Page, Page.id == Chunk.page_id)
            .join(Doc, Doc.id == Page.doc_id)
            .where(Citation.message_id == msg.id, Doc.user_id == user.id)
            .order_by(Citation.number)
        )
        messages.append(
            {
                **public(msg, "role", "text"),
                "sources": [
                    dict(
                        number=r.number,
                        document_id=d.id,
                        name=d.name,
                        page=p,
                        excerpt=r.excerpt,
                        chunk_id=r.chunk_id,
                    )
                    for r, d, p in refs
                ],
            }
        )
    return {**public(chat, "title", "selection"), "messages": messages}


@router.delete("/conversations/{key}")
def remove(key: str, s: DB, user: Owner):
    s.delete(owned(s, Chat, key, user))
    s.commit()
    return {"ok": True}


def respond(data, s, user):
    chat = (
        owned(s, Chat, data.conversation_id, user)
        if data.conversation_id
        else Chat(user_id=user.id, title=data.query[:80], selection=[])
    )
    previous = (
        list(
            s.scalars(
                select(Message.text)
                .where(Message.chat_id == chat.id, Message.role == "user")
                .order_by(Message.created_at.desc())
                .limit(3)
            )
        )
        if chat.id
        else []
    )
    hits = retrieve(s, user, data.query, data.documents, data.category, k=data.limit)
    if not hits and re.search(r"\b(summary|summarize|overview|key points)\b", data.query, re.I):
        stmt = (
            select(Chunk, Page, Doc)
            .join(Page, Page.id == Chunk.page_id)
            .join(Doc, Doc.id == Page.doc_id)
            .where(Doc.user_id == user.id, Doc.status == "Completed")
        )
        if data.documents:
            stmt = stmt.where(Doc.id.in_(data.documents))
        if data.category:
            stmt = stmt.where(Doc.category == data.category)
        hits = [
            dict(
                chunk_id=c.id,
                document_id=d.id,
                name=d.name,
                page=p.number,
                excerpt=c.text,
                keyword=0,
                semantic=0,
            )
            for c, p, d in s.execute(stmt.order_by(Page.number, Chunk.position).limit(data.limit))
        ]
    try:
        response, refs, tokens = answer(data.query, hits, previous)
    except Exception:
        raise HTTPException(502, "AI provider unavailable. Check configuration.") from None
    from ..db import now

    chat.updated_at = now()
    chat.selection = data.documents
    s.add(chat)
    s.flush()
    s.add(Message(chat_id=chat.id, role="user", text=data.query))
    s.flush()
    reply = Message(chat_id=chat.id, role="assistant", text=response)
    s.add(reply)
    s.flush()
    for r in refs:
        s.add(
            Citation(
                message_id=reply.id,
                number=r["number"],
                chunk_id=r["chunk_id"],
                excerpt=r["excerpt"],
            )
        )
    s.add(Usage(user_id=user.id, action="chat", provider=cfg.provider, tokens=tokens))
    s.commit()
    return dict(conversation_id=chat.id, text=response, sources=refs, tokens=tokens)


@router.post("/ai/chat")
def ask(data: Question, s: DB, user: Owner):
    return respond(data, s, user)


@router.post("/ai/chat/stream")
def stream(data: Question, s: DB, user: Owner):
    result = respond(data, s, user)

    def events():
        # Only release text once all references have been checked.
        for part in re.findall(r".{1,24}", result["text"], re.S):
            yield "data: " + json.dumps({"delta": part}) + "\n\n"
        yield "data: " + json.dumps({"done": result}) + "\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
