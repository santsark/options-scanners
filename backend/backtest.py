"""Per-ticker walk-forward heuristic backtest.

For each historical bar we compute the price-based (80-point) score using the
data available UP TO AND INCLUDING that bar, then measure the forward 5/10/20
day close-to-close return. We aggregate stats for A+ CALL and A+ PUT dates.

Options components (OI, IV Rank, PCR) cannot be reconstructed historically and
are excluded — this backtest is heuristic and intended to give directional
context, not a validated edge.
"""
from __future__ import annotations
import asyncio
import logging
from typing import Optional
import yfinance as yf
import pandas as pd
import numpy as np

from indicators import ema as _ema, macd as _macd, rsi as _rsi, atr as _atr
from scoring import score_ticker, verdict, DEFAULT_WEIGHTS

logger = logging.getLogger(__name__)


def _score_row(row: dict, weights: dict) -> dict:
    return score_ticker(row, weights)


def _walk_scores(hist: pd.DataFrame, weights: dict) -> pd.DataFrame:
    """Vectorised computation of daily indicators + score for the whole history.

    Rolling windows: EMA20/50, MACD(12,26,9), RSI(14), ATR(14), vol20, resistance/support
    over prior 20 bars (excluding today).
    """
    if len(hist) < 100:
        return pd.DataFrame()

    close = hist["Close"]
    high = hist["High"]
    low = hist["Low"]
    volume = hist["Volume"]

    ema20 = _ema(close, 20)
    ema50 = _ema(close, 50)
    macd_line, macd_sig = _macd(close)
    rsi14 = _rsi(close, 14)
    atr14 = _atr(high, low, close, 14)
    vol_avg20 = volume.rolling(20).mean()
    # Prior-20-bar high/low excluding today
    resistance = high.shift(1).rolling(20).max()
    support = low.shift(1).rolling(20).min()
    atr_prev = atr14.shift(5)

    df = pd.DataFrame({
        "close": close, "high": high, "low": low, "volume": volume,
        "ema20": ema20, "ema50": ema50, "macd": macd_line, "macd_signal": macd_sig,
        "rsi": rsi14, "atr": atr14, "atr_prev": atr_prev,
        "vol_avg20": vol_avg20, "resistance": resistance, "support": support,
    }).dropna()

    if df.empty:
        return df

    df["volratio"] = df["volume"] / df["vol_avg20"].replace(0, np.nan)

    # Row-wise scoring (fast enough for ~250 bars per ticker)
    call_scores, put_scores, verdicts = [], [], []
    for _, row in df.iterrows():
        ind = {
            "price": row["close"], "ema20": row["ema20"], "ema50": row["ema50"],
            "macd": row["macd"], "macd_signal": row["macd_signal"],
            "rsi": row["rsi"], "atr": row["atr"], "atr_prev": row["atr_prev"],
            "volratio": row["volratio"] if not pd.isna(row["volratio"]) else 0.0,
            "resistance": row["resistance"], "support": row["support"],
        }
        sc = score_ticker(ind, weights)
        call_scores.append(sc["call_score"])
        put_scores.append(sc["put_score"])
        verdicts.append(verdict(sc["call_score"], sc["put_score"]))

    df["call_score"] = call_scores
    df["put_score"] = put_scores
    df["verdict"] = verdicts
    return df


def _fwd_returns(df: pd.DataFrame, mask: pd.Series, horizons=(5, 10, 20)) -> dict:
    """Compute stats for forward returns after each True bar in mask."""
    stats = {"n": int(mask.sum())}
    for h in horizons:
        fwd = df["close"].shift(-h) / df["close"] - 1
        vals = fwd[mask].dropna()
        if len(vals) == 0:
            stats[f"h{h}"] = None
            continue
        stats[f"h{h}"] = {
            "n": int(len(vals)),
            "mean_pct": float(round(vals.mean() * 100, 2)),
            "median_pct": float(round(vals.median() * 100, 2)),
            "win_rate": float(round((vals > 0).mean() * 100, 1)),
            "best_pct": float(round(vals.max() * 100, 2)),
            "worst_pct": float(round(vals.min() * 100, 2)),
        }
    return stats


async def backtest_symbol(symbol: str, weights: dict, threshold: float = 70.0, lookback_days: str = "2y") -> dict:
    """Return heuristic per-ticker backtest for A+ CALL and A+ PUT signals."""
    def _load():
        t = yf.Ticker(symbol)
        return t.history(period=lookback_days, interval="1d", auto_adjust=False)

    hist = await asyncio.to_thread(_load)
    if hist is None or hist.empty or len(hist) < 120:
        return {"symbol": symbol, "available": False, "reason": "insufficient history"}

    df = _walk_scores(hist, weights)
    if df.empty:
        return {"symbol": symbol, "available": False, "reason": "no scored bars"}

    # For each bar, define A+ CALL / A+ PUT using the specified threshold on price-only score
    call_mask = (df["call_score"] >= threshold) & (df["call_score"] >= df["put_score"])
    put_mask = (df["put_score"] >= threshold)

    # Recent signal dates (top 20 by date desc)
    def _recent(mask, side):
        rows = df[mask].tail(20)
        return [
            {"date": idx.strftime("%Y-%m-%d"),
             "score": float(round(row["call_score" if side == "call" else "put_score"], 2)),
             "price": float(round(row["close"], 2))}
            for idx, row in rows.iterrows()
        ]

    return {
        "symbol": symbol,
        "available": True,
        "threshold": threshold,
        "lookback": lookback_days,
        "bars_scored": int(len(df)),
        "call": {
            **_fwd_returns(df, call_mask),
            "recent_dates": _recent(call_mask, "call"),
        },
        "put": {
            **_fwd_returns(df, put_mask),
            "recent_dates": _recent(put_mask, "put"),
        },
        "note": "Heuristic — price-based score only. Options components (IV Rank, OI, PCR) not reconstructed historically.",
    }
