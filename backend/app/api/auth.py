import hashlib
import secrets
import smtplib
import ssl
import time
from datetime import timedelta
from email.message import EmailMessage
from threading import Lock
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import cfg
from ..db import Audit, Token, User, db, now, public

router = APIRouter(prefix="/auth", tags=["Authentication"])
DB = Annotated[Session, Depends(db)]
hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_urlsafe())
limits = {}
lock = Lock()
Password = Annotated[str, Field(min_length=10, max_length=128)]
Name = Annotated[str, Field(min_length=1, max_length=70, pattern=r"\S")]


class Contact(BaseModel):
    email: EmailStr


class Login(Contact):
    password: Password


class Register(Login):
    name: Name


class Reset(BaseModel):
    token: str = Field(min_length=32, max_length=200)
    password: Password


class Change(BaseModel):
    current: str
    password: Password


class Profile(BaseModel):
    name: Name
    ocr: bool
    summarize: bool


def limit(request: Request):
    key = f"auth:{request.client.host}:{int(time.time()) // 60}"
    if cfg.redis_url:
        from redis import Redis

        client = Redis.from_url(cfg.redis_url, socket_timeout=2)
        hits = client.pipeline().incr(key).expire(key, 90).execute()[0]
    else:
        with lock:
            if len(limits) > 5000:
                limits.clear()
            hits = limits[key] = limits.get(key, 0) + 1
    if hits > 20:
        raise HTTPException(429, "Try again in a minute")
    same_origin(request)


def same_origin(request: Request):
    if request.headers.get("origin", cfg.origin) != cfg.origin:
        raise HTTPException(403, "Origin denied")


def invalid():
    raise HTTPException(401, "Invalid or expired credentials")


def verify(user, password):
    try:
        hasher.verify(user.password if user else dummy, password)
    except VerificationError:
        invalid()
    if not user or not user.active:
        invalid()


def current(
    s: DB,
    auth: Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))],
):
    if not auth:
        invalid()
    try:
        claims = jwt.decode(
            auth.credentials,
            cfg.jwt_secret,
            algorithms=["HS256"],
            audience="documind",
            options={"require": ["sub", "exp", "sid", "ver"]},
        )
    except jwt.InvalidTokenError:
        invalid()
    user = s.get(User, claims["sub"])
    token = s.get(Token, claims["sid"])
    if (
        not user
        or not user.active
        or user.epoch != claims["ver"]
        or not token
        or token.revoked
        or token.user_id != user.id
    ):
        invalid()
    return user


Owner = Annotated[User, Depends(current)]


def admin(user: Owner):
    if not user.admin:
        raise HTTPException(403, "Admin required")
    return user


Admin = Annotated[User, Depends(admin)]


def digest(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def revoke(s, user):
    user.epoch += 1
    s.execute(update(Token).where(Token.user_id == user.id).values(revoked=True))


def create_token(s, user, kind, life):
    raw = secrets.token_urlsafe(40)
    row = Token(user_id=user.id, kind=kind, digest=digest(raw), expires=now() + life)
    s.add(row)
    s.flush()
    return row.id, raw


def consume(s, raw, kind):
    user_id = s.scalar(
        update(Token)
        .where(
            Token.digest == digest(raw),
            Token.kind == kind,
            Token.revoked.is_(False),
            Token.expires > now(),
        )
        .values(revoked=True)
        .returning(Token.user_id)
    )
    if not user_id:
        invalid()
    user = s.get(User, user_id)
    if not user.active:
        invalid()
    return user


def profile(u):
    return public(u, "email", "name", "ocr", "summarize", "admin")


def issue(s, user, response):
    sid, raw = create_token(s, user, "refresh", timedelta(days=7))
    access = jwt.encode(
        dict(
            sub=user.id, exp=now() + timedelta(minutes=15), ver=user.epoch, sid=sid, aud="documind"
        ),
        cfg.jwt_secret,
        algorithm="HS256",
    )
    s.commit()
    response.set_cookie(
        "dm_refresh",
        raw,
        max_age=604800,
        secure=cfg.secure_cookie,
        httponly=True,
        samesite="strict",
        path="/api/v1/auth",
    )
    response.headers["Cache-Control"] = "no-store"
    return {"access_token": access, "token_type": "bearer", "user": profile(user)}


@router.post("/register", status_code=201, dependencies=[Depends(limit)])
def register(data: Register, s: DB, response: Response):
    user = User(email=str(data.email).lower(), name=data.name, password=hasher.hash(data.password))
    s.add(user)
    try:
        s.flush()
    except IntegrityError:
        raise HTTPException(409, "Email already registered") from None
    s.add(Audit(user_id=user.id, action="Registration"))
    return issue(s, user, response)


@router.post("/login", dependencies=[Depends(limit)])
def login(data: Login, s: DB, response: Response):
    user = s.scalar(select(User).where(User.email == str(data.email).lower()))
    verify(user, data.password)
    s.add(Audit(user_id=user.id, action="Sign in"))
    return issue(s, user, response)


@router.post("/refresh", dependencies=[Depends(same_origin)])
def refresh(request: Request, s: DB, response: Response):
    return issue(s, consume(s, request.cookies.get("dm_refresh", ""), "refresh"), response)


@router.post("/logout", dependencies=[Depends(same_origin)])
def logout(request: Request, s: DB, response: Response):
    s.execute(
        update(Token)
        .where(Token.digest == digest(request.cookies.get("dm_refresh", "")))
        .values(revoked=True)
    )
    s.commit()
    response.delete_cookie("dm_refresh", path="/api/v1/auth")
    return {"ok": True}


@router.get("/me")
def me(user: Owner):
    return profile(user)


@router.patch("/me")
def edit(data: Profile, user: Owner, s: DB):
    for k, v in data.model_dump().items():
        setattr(user, k, v)
    s.commit()
    return profile(user)


@router.post("/password", dependencies=[Depends(limit)])
def password(data: Change, user: Owner, s: DB):
    verify(user, data.current)
    revoke(s, user)
    user.password = hasher.hash(data.password)
    s.commit()
    return {"ok": True}


def send_reset(address, raw):
    msg = EmailMessage()
    msg["Subject"] = "Reset your DocuMind password"
    msg["From"] = cfg.smtp_from
    msg["To"] = address
    msg.set_content(f"Open within 20 minutes: {cfg.origin}/reset#{raw}")
    with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=12) as server:
        server.starttls(context=ssl.create_default_context())
        if cfg.smtp_user:
            server.login(cfg.smtp_user, cfg.smtp_password)
        server.send_message(msg)


@router.post("/forgot-password", dependencies=[Depends(limit)])
def forgot(data: Contact, s: DB, tasks: BackgroundTasks):
    if not cfg.smtp_host:
        raise HTTPException(503, "Password email requires SMTP configuration")
    user = s.scalar(select(User).where(User.email == str(data.email).lower()))
    if user and user.active:
        _, raw = create_token(s, user, "reset", timedelta(minutes=20))
        s.commit()
        tasks.add_task(send_reset, user.email, raw)
    return {"ok": True}


@router.post("/reset-password", dependencies=[Depends(limit)])
def reset(data: Reset, s: DB):
    user = consume(s, data.token, "reset")
    revoke(s, user)
    user.password = hasher.hash(data.password)
    s.commit()
    return {"ok": True}
