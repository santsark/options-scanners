"""FastAPI server for the A+ Call/Put S&P 500 scanner."""
from __future__ import annotations
import asyncio
import logging
import os
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, APIRouter, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel
import yfinance as yf
import pandas as pd

from sp500_universe import fetch_sp500
from scan_service import run_price_scan
from indicators import compute_all, ema as _ema, macd as _macd, rsi as _rsi
from scoring import score_ticker, verdict, DEFAULT_WEIGHTS
from options_service import fetch_options_metrics, log_iv_and_get_rank
from stocktwits_service import fetch_sentiment
from auth import build_router as build_auth_router
from watchlist import build_router as build_watchlist_router
from backtest import backtest_symbol
from alerts import process_alerts_for_scan
import scheduler as sched

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]

app = FastAPI(title="A+ S&P 500 Scanner")
api = APIRouter(prefix="/api")

# In-memory scan state (single-process only)
scan_state: dict = {
    "status": "idle",
    "processed": 0,
    "total": 0,
    "current_symbol": "",
    "started_at": None,
    "finished_at": None,
    "error": None,
}


class WeightsIn(BaseModel):
    weights: dict


async def _ensure_universe() -> list[dict]:
    doc = await db.universe.find_one({"_id": "sp500"})
    if doc and doc.get("tickers") and len(doc["tickers"]) >= 400:
        return doc["tickers"]
    tickers = await asyncio.to_thread(fetch_sp500)
    if tickers:
        await db.universe.update_one(
            {"_id": "sp500"},
            {"$set": {"tickers": tickers, "updated_at": datetime.now(timezone.utc).isoformat()}},
            upsert=True,
        )
    return tickers


async def _get_weights() -> dict:
    doc = await db.settings.find_one({"_id": "weights"})
    if doc and doc.get("weights"):
        return doc["weights"]
    return dict(DEFAULT_WEIGHTS)


@api.get("/")
async def root():
    return {"service": "aplus-scanner", "status": "ok"}


@api.get("/universe")
async def get_universe():
    tickers = await _ensure_universe()
    sectors = sorted({t["sector"] for t in tickers if t.get("sector")})
    return {"count": len(tickers), "sectors": sectors, "tickers": tickers}


@api.get("/weights")
async def get_weights():
    return {"weights": await _get_weights(), "defaults": DEFAULT_WEIGHTS}


@api.put("/weights")
async def put_weights(body: WeightsIn):
    w = body.weights
    total = sum(w.values())
    if abs(total - 100) > 0.01:
        raise HTTPException(400, f"Weights must total 100 (got {total})")
    for k in DEFAULT_WEIGHTS:
        if k not in w:
            raise HTTPException(400, f"Missing weight: {k}")
    await db.settings.update_one({"_id": "weights"}, {"$set": {"weights": w}}, upsert=True)
    return {"weights": w}


@api.get("/scan/status")
async def scan_status():
    return scan_state


@api.get("/scan/results")
async def scan_results():
    doc = await db.scan_cache.find_one({"_id": "latest"}, {"_id": 0})
    if not doc:
        return {"results": [], "updated_at": None, "weights": await _get_weights()}
    return doc


async def _background_scan():
    global scan_state
    try:
        scan_state["status"] = "running"
        scan_state["processed"] = 0
        scan_state["current_symbol"] = ""
        scan_state["error"] = None
        scan_state["started_at"] = datetime.now(timezone.utc).isoformat()

        universe = await _ensure_universe()
        weights = await _get_weights()
        scan_state["total"] = len(universe)

        def on_prog(processed, total, sym):
            scan_state["processed"] = processed
            scan_state["total"] = total
            scan_state["current_symbol"] = sym

        results = await run_price_scan(universe, weights, on_progress=on_prog)
        results.sort(key=lambda r: r.get("call_score", 0), reverse=True)

        await db.scan_cache.update_one(
            {"_id": "latest"},
            {"$set": {
                "results": results,
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "weights": weights,
            }},
            upsert=True,
        )
        # Post-scan: dispatch alerts to opted-in users
        try:
            alert_summary = await process_alerts_for_scan(db, results)
            logger.info(f"alerts dispatched: {alert_summary}")
        except Exception as e:
            logger.warning(f"alert dispatch failed: {e}")
        scan_state["status"] = "done"
        scan_state["finished_at"] = datetime.now(timezone.utc).isoformat()
    except Exception as e:
        logger.exception("scan failed")
        scan_state["status"] = "error"
        scan_state["error"] = str(e)


@api.post("/scan/run")
async def start_scan():
    if scan_state["status"] == "running":
        return {"started": False, "reason": "already running", "state": scan_state}
    asyncio.create_task(_background_scan())
    return {"started": True, "state": scan_state}


def _safe_float(v):
    return None if v is None or pd.isna(v) else float(v)


@api.get("/ticker/{symbol}")
async def ticker_detail(symbol: str):
    symbol = symbol.upper().strip()

    def _load():
        t = yf.Ticker(symbol)
        hist = t.history(period="1y", interval="1d", auto_adjust=False)
        try:
            info = t.info or {}
        except Exception:
            info = {}
        return hist, info

    try:
        hist, info = await asyncio.to_thread(_load)
    except Exception as e:
        raise HTTPException(500, f"yfinance failed: {e}")

    if hist is None or hist.empty or len(hist) < 60:
        raise HTTPException(404, "insufficient price data")

    ind = compute_all(hist)
    if ind is None:
        raise HTTPException(500, "indicator computation failed")

    opts = await asyncio.to_thread(fetch_options_metrics, symbol, ind["price"])
    iv_rank = await log_iv_and_get_rank(db, symbol, opts.get("atm_iv")) if opts else None

    weights = await _get_weights()
    sc = score_ticker(
        ind,
        weights,
        call_oi=opts.get("call_oi") if opts else None,
        put_oi=opts.get("put_oi") if opts else None,
        pcr=opts.get("pcr") if opts else None,
        iv_rank=iv_rank,
    )

    hist2 = hist.dropna(subset=["Close"]).tail(260).copy()
    e20 = _ema(hist2["Close"], 20)
    e50 = _ema(hist2["Close"], 50)
    mline, msig = _macd(hist2["Close"])
    r14 = _rsi(hist2["Close"], 14)

    candles = []
    for idx, row in hist2.iterrows():
        candles.append({
            "date": idx.strftime("%Y-%m-%d"),
            "open": float(row["Open"]),
            "high": float(row["High"]),
            "low": float(row["Low"]),
            "close": float(row["Close"]),
            "volume": int(row["Volume"]) if not pd.isna(row["Volume"]) else 0,
            "ema20": _safe_float(e20.loc[idx]),
            "ema50": _safe_float(e50.loc[idx]),
            "macd": _safe_float(mline.loc[idx]),
            "macd_signal": _safe_float(msig.loc[idx]),
            "rsi": _safe_float(r14.loc[idx]),
        })

    def _get(k):
        return info.get(k)

    fifty_two_high = _get("fiftyTwoWeekHigh")
    fifty_two_low = _get("fiftyTwoWeekLow")
    range_pos = None
    if fifty_two_high and fifty_two_low and fifty_two_high > fifty_two_low:
        range_pos = round((ind["price"] - fifty_two_low) / (fifty_two_high - fifty_two_low) * 100, 1)

    fundamentals = {
        "market_cap": _get("marketCap"),
        "sector": _get("sector"),
        "industry": _get("industry"),
        "trailing_pe": _get("trailingPE"),
        "forward_pe": _get("forwardPE"),
        "eps": _get("trailingEps"),
        "dividend_yield": _get("dividendYield"),
        "beta": _get("beta"),
        "profit_margin": _get("profitMargins"),
        "fifty_two_high": fifty_two_high,
        "fifty_two_low": fifty_two_low,
        "range_pos_pct": range_pos,
        "long_name": _get("longName") or _get("shortName") or symbol,
    }

    return {
        "symbol": symbol,
        "indicators": {
            **ind,
            "iv_rank": iv_rank,
            "atm_iv": opts.get("atm_iv") if opts else None,
            "call_oi": opts.get("call_oi") if opts else None,
            "put_oi": opts.get("put_oi") if opts else None,
            "pcr": opts.get("pcr") if opts else None,
            "expiry": opts.get("expiry") if opts else None,
        },
        "score": {**sc, "verdict": verdict(sc["call_score"], sc["put_score"])},
        "candles": candles,
        "fundamentals": fundamentals,
        "weights": weights,
    }


@api.get("/sentiment/{symbol}")
async def sentiment(symbol: str):
    return await asyncio.to_thread(fetch_sentiment, symbol.upper())


@api.get("/backtest/{symbol}")
async def backtest_route(symbol: str, threshold: float = 70.0, lookback: str = "2y"):
    weights = await _get_weights()
    return await backtest_symbol(symbol.upper(), weights, threshold=threshold, lookback_days=lookback)


@api.get("/scheduler/status")
async def scheduler_status():
    return {"next_run": sched.next_run()}


app.include_router(api)
app.include_router(build_auth_router(db), prefix="/api")
app.include_router(build_watchlist_router(db), prefix="/api")

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def _startup():
    sched.start(_background_scan)


@app.on_event("shutdown")
async def _shutdown():
    sched.shutdown()
    client.close()
