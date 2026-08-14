"""Fetch option chain metrics: atm_iv, call/put OI, PCR (all within +/-10% of spot).

Also computes IV Rank from stored history in Mongo.
"""
from __future__ import annotations
import logging
from datetime import datetime, timezone
import yfinance as yf
import pandas as pd

logger = logging.getLogger(__name__)


def _pick_expiry(expiries: list[str], target_days: int = 35) -> str | None:
    if not expiries:
        return None
    today = datetime.now(timezone.utc).date()
    best = None
    best_delta = 10**9
    for e in expiries:
        try:
            d = datetime.strptime(e, "%Y-%m-%d").date()
        except Exception:
            continue
        delta = abs((d - today).days - target_days)
        if delta < best_delta:
            best_delta = delta
            best = e
    return best


def fetch_options_metrics(symbol: str, spot: float) -> dict:
    """Returns {atm_iv, call_oi, put_oi, pcr, expiry} or empty dict if unavailable."""
    try:
        t = yf.Ticker(symbol)
        expiries = list(t.options or [])
        expiry = _pick_expiry(expiries, 35)
        if not expiry:
            return {}
        chain = t.option_chain(expiry)
        calls = chain.calls
        puts = chain.puts
        if calls is None or puts is None or calls.empty or puts.empty:
            return {}

        lo = spot * 0.9
        hi = spot * 1.1
        c_near = calls[(calls["strike"] >= lo) & (calls["strike"] <= hi)]
        p_near = puts[(puts["strike"] >= lo) & (puts["strike"] <= hi)]

        call_oi = float(c_near["openInterest"].fillna(0).sum())
        put_oi = float(p_near["openInterest"].fillna(0).sum())

        call_vol = float(c_near["volume"].fillna(0).sum())
        put_vol = float(p_near["volume"].fillna(0).sum())
        pcr = (put_vol / call_vol) if call_vol > 0 else None

        # ATM IV: call whose strike is nearest to spot
        if not calls.empty:
            idx = (calls["strike"] - spot).abs().idxmin()
            atm_iv = float(calls.loc[idx, "impliedVolatility"])
        else:
            atm_iv = None

        return {
            "atm_iv": atm_iv,
            "call_oi": call_oi,
            "put_oi": put_oi,
            "pcr": pcr,
            "expiry": expiry,
        }
    except Exception as e:
        logger.warning(f"Options fetch failed for {symbol}: {e}")
        return {}


async def log_iv_and_get_rank(db, symbol: str, atm_iv: float | None) -> float | None:
    """Insert today's IV reading; compute IV Rank (percentile) if >= 20 stored readings.
    Returns iv_rank in [0,1] or None.
    """
    if atm_iv is None:
        return None
    today = datetime.now(timezone.utc).date().isoformat()
    coll = db.iv_history
    # Idempotent per (symbol, date)
    await coll.update_one(
        {"symbol": symbol, "date": today},
        {"$set": {"symbol": symbol, "date": today, "iv": float(atm_iv)}},
        upsert=True,
    )
    cursor = coll.find({"symbol": symbol}, {"_id": 0, "iv": 1})
    ivs = [d["iv"] async for d in cursor if d.get("iv") is not None]
    if len(ivs) < 20:
        return None
    below = sum(1 for v in ivs if v <= atm_iv)
    return round(below / len(ivs), 4)
