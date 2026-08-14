"""Orchestrates the price-based scan across all S&P 500 tickers using batched yfinance downloads."""
from __future__ import annotations
import asyncio
import logging
import time
from datetime import datetime, timezone
from typing import Callable
import yfinance as yf
import pandas as pd

from indicators import compute_all
from scoring import score_ticker, verdict, DEFAULT_WEIGHTS

logger = logging.getLogger(__name__)

CHUNK_SIZE = 50


def _run_batch_download(symbols: list[str]) -> pd.DataFrame:
    """Blocking call to yfinance batched download."""
    return yf.download(
        tickers=" ".join(symbols),
        period="1y",
        interval="1d",
        group_by="ticker",
        threads=True,
        progress=False,
        auto_adjust=False,
    )


async def run_price_scan(
    universe: list[dict],
    weights: dict,
    on_progress: Callable[[int, int, str], None] | None = None,
) -> list[dict]:
    """Returns a list of per-ticker score rows (price-based only)."""
    results = []
    symbols = [u["symbol"] for u in universe]
    meta = {u["symbol"]: u for u in universe}
    total = len(symbols)
    processed = 0

    for i in range(0, total, CHUNK_SIZE):
        chunk = symbols[i : i + CHUNK_SIZE]
        started = time.time()
        try:
            df = await asyncio.to_thread(_run_batch_download, chunk)
        except Exception as e:
            logger.warning(f"Batch download failed for chunk starting {chunk[0]}: {e}")
            df = None

        for sym in chunk:
            processed += 1
            try:
                if df is None:
                    raise RuntimeError("batch failed")
                # yfinance returns multi-level cols when multiple tickers
                if isinstance(df.columns, pd.MultiIndex):
                    if sym not in df.columns.get_level_values(0):
                        raise RuntimeError("no data")
                    tdf = df[sym].dropna(how="all")
                else:
                    tdf = df.dropna(how="all")
                if tdf.empty or len(tdf) < 60:
                    raise RuntimeError("insufficient bars")
                ind = compute_all(tdf)
                if ind is None:
                    raise RuntimeError("indicator compute failed")
                sc = score_ticker(ind, weights)
                results.append({
                    "symbol": sym,
                    "name": meta[sym]["name"],
                    "sector": meta[sym]["sector"],
                    "price": ind["price"],
                    "rsi": round(ind["rsi"], 2),
                    "volratio": round(ind["volratio"], 2),
                    "above_ema20": ind["price"] > ind["ema20"],
                    "above_ema50": ind["price"] > ind["ema50"],
                    "macd_bull": ind["macd"] > ind["macd_signal"],
                    "breakout": ind["price"] > ind["resistance"],
                    "breakdown": ind["price"] < ind["support"],
                    "atr_rising": ind["atr"] > ind["atr_prev"],
                    "call_score": sc["call_score"],
                    "put_score": sc["put_score"],
                    "call_components": sc["call_components"],
                    "put_components": sc["put_components"],
                    "verdict": verdict(sc["call_score"], sc["put_score"]),
                    "options_pending": True,
                    "pcr": None,
                    "iv_rank": None,
                    "error": None,
                })
            except Exception as e:
                results.append({
                    "symbol": sym,
                    "name": meta[sym]["name"],
                    "sector": meta[sym]["sector"],
                    "error": str(e),
                    "call_score": 0,
                    "put_score": 0,
                    "verdict": "—",
                    "options_pending": True,
                })
            if on_progress:
                on_progress(processed, total, sym)
        logger.info(f"Chunk {i}-{i+len(chunk)} done in {time.time()-started:.1f}s")

    return results
