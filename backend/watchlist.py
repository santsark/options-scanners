"""Per-user watchlists and alert preferences."""
from __future__ import annotations
import re
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional

from auth import get_current_user_from_request

SYMBOL_RE = re.compile(r"^[A-Z0-9.\-]{1,10}$")


class WatchAdd(BaseModel):
    symbol: str

    @field_validator("symbol")
    @classmethod
    def _sym(cls, v: str) -> str:
        v = (v or "").upper().strip()
        if not SYMBOL_RE.match(v):
            raise ValueError("invalid ticker symbol")
        return v


class AlertPrefs(BaseModel):
    enabled: bool
    email: Optional[EmailStr] = None
    threshold: float = 70.0  # score threshold for triggering


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


def build_router(db) -> APIRouter:
    r = APIRouter(prefix="/watchlist", tags=["watchlist"])

    async def _user(request: Request):
        u = await get_current_user_from_request(request, db)
        if not u:
            raise HTTPException(401, "Not authenticated")
        return u

    @r.get("")
    async def list_watch(request: Request):
        user = await _user(request)
        cursor = db.watchlist.find({"user_id": user["user_id"]}, {"_id": 0})
        items = [d async for d in cursor]
        return {"symbols": [i["symbol"] for i in items], "items": items}

    @r.post("")
    async def add_watch(body: WatchAdd, request: Request):
        user = await _user(request)
        sym = body.symbol.upper().strip()
        if not sym:
            raise HTTPException(400, "symbol required")
        await db.watchlist.update_one(
            {"user_id": user["user_id"], "symbol": sym},
            {"$setOnInsert": {"user_id": user["user_id"], "symbol": sym, "created_at": _now_iso()}},
            upsert=True,
        )
        return {"ok": True, "symbol": sym}

    @r.delete("/{symbol}")
    async def del_watch(symbol: str, request: Request):
        user = await _user(request)
        await db.watchlist.delete_one({"user_id": user["user_id"], "symbol": symbol.upper()})
        return {"ok": True}

    @r.get("/alerts")
    async def get_alerts(request: Request):
        user = await _user(request)
        doc = await db.alert_prefs.find_one({"user_id": user["user_id"]}, {"_id": 0})
        if not doc:
            return {"enabled": False, "email": user.get("email"), "threshold": 70.0}
        return {"enabled": doc.get("enabled", False), "email": doc.get("email") or user.get("email"), "threshold": doc.get("threshold", 70.0)}

    @r.put("/alerts")
    async def put_alerts(body: AlertPrefs, request: Request):
        user = await _user(request)
        payload = {
            "user_id": user["user_id"],
            "enabled": bool(body.enabled),
            "email": body.email or user.get("email"),
            "threshold": float(body.threshold),
            "updated_at": _now_iso(),
        }
        await db.alert_prefs.update_one(
            {"user_id": user["user_id"]}, {"$set": payload}, upsert=True
        )
        return {"ok": True, **payload, "user_id": user["user_id"]}

    return r
