"""Emergent-managed Google Auth for FastAPI + Motor."""
from __future__ import annotations
import os
import uuid
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

import requests
from fastapi import APIRouter, HTTPException, Request, Response, Depends
from pydantic import BaseModel

logger = logging.getLogger(__name__)

EMERGENT_SESSION_URL = "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data"
SESSION_TTL_DAYS = 7
COOKIE_NAME = "session_token"


class SessionExchangeIn(BaseModel):
    session_id: str


def _now():
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.isoformat()


async def get_current_user_from_request(request: Request, db) -> Optional[dict]:
    """Look up user via session_token cookie or Authorization: Bearer header."""
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        auth = request.headers.get("Authorization") or request.headers.get("authorization")
        if auth and auth.lower().startswith("bearer "):
            token = auth.split(None, 1)[1].strip()
    if not token:
        return None

    session = await db.user_sessions.find_one({"session_token": token}, {"_id": 0})
    if not session:
        return None

    expires_at = session.get("expires_at")
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)
    if expires_at and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at and expires_at < _now():
        return None

    user = await db.users.find_one({"user_id": session["user_id"]}, {"_id": 0})
    return user


def require_user(db_getter):
    """Dependency factory: raises 401 if not authed. Pass a callable returning db."""
    async def _dep(request: Request) -> dict:
        user = await get_current_user_from_request(request, db_getter())
        if not user:
            raise HTTPException(status_code=401, detail="Not authenticated")
        return user
    return _dep


def build_router(db) -> APIRouter:
    r = APIRouter(prefix="/auth", tags=["auth"])

    @r.post("/session")
    async def exchange_session(body: SessionExchangeIn, response: Response):
        import asyncio
        def _call():
            return requests.get(
                EMERGENT_SESSION_URL,
                headers={"X-Session-ID": body.session_id},
                timeout=15,
            )
        try:
            emergent = await asyncio.to_thread(_call)
        except Exception as e:
            raise HTTPException(502, f"Emergent auth unreachable: {e}")

        if emergent.status_code != 200:
            raise HTTPException(401, f"Invalid session_id (emergent {emergent.status_code})")

        data = emergent.json()
        email = data.get("email")
        name = data.get("name")
        picture = data.get("picture")
        session_token = data.get("session_token")
        if not email or not session_token:
            raise HTTPException(500, "emergent response missing fields")

        # Upsert user by email
        existing = await db.users.find_one({"email": email}, {"_id": 0})
        if existing:
            user_id = existing["user_id"]
            await db.users.update_one(
                {"user_id": user_id},
                {"$set": {"name": name, "picture": picture, "last_login": _iso(_now())}},
            )
        else:
            user_id = f"user_{uuid.uuid4().hex[:12]}"
            await db.users.insert_one({
                "user_id": user_id,
                "email": email,
                "name": name,
                "picture": picture,
                "created_at": _iso(_now()),
                "last_login": _iso(_now()),
            })

        expires_at = _now() + timedelta(days=SESSION_TTL_DAYS)
        await db.user_sessions.insert_one({
            "session_token": session_token,
            "user_id": user_id,
            "created_at": _iso(_now()),
            "expires_at": _iso(expires_at),
        })

        response.set_cookie(
            key=COOKIE_NAME,
            value=session_token,
            max_age=SESSION_TTL_DAYS * 24 * 3600,
            httponly=True,
            secure=True,
            samesite="none",
            path="/",
        )
        return {
            "user": {
                "user_id": user_id,
                "email": email,
                "name": name,
                "picture": picture,
            }
        }

    @r.get("/me")
    async def me(request: Request):
        user = await get_current_user_from_request(request, db)
        if not user:
            raise HTTPException(401, "Not authenticated")
        return user

    @r.post("/logout")
    async def logout(request: Request, response: Response):
        token = request.cookies.get(COOKIE_NAME)
        if not token:
            auth = request.headers.get("Authorization") or ""
            if auth.lower().startswith("bearer "):
                token = auth.split(None, 1)[1].strip()
        if token:
            await db.user_sessions.delete_one({"session_token": token})
        response.delete_cookie(COOKIE_NAME, path="/", samesite="none", secure=True)
        return {"ok": True}

    return r
