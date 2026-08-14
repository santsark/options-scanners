"""A+ Call/Put scoring engine. Implements the algorithm EXACTLY as specified."""
from typing import Optional


DEFAULT_WEIGHTS = {
    "volume": 15,
    "rsi": 10,
    "ema20": 10,
    "ema50": 10,
    "macd": 10,
    "breakout": 15,
    "atr": 5,
    "oi": 10,
    "iv_rank": 5,
    "pcr": 5,
    "rr": 5,
}

PRICE_COMPONENTS = ["volume", "rsi", "ema20", "ema50", "macd", "breakout", "atr", "rr"]
OPTIONS_COMPONENTS = ["oi", "iv_rank", "pcr"]


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def _clamp_component(v: float, w: float) -> float:
    return max(0.0, min(w, v))


def score_ticker(
    ind: dict,
    weights: dict,
    call_oi: Optional[float] = None,
    put_oi: Optional[float] = None,
    pcr: Optional[float] = None,
    iv_rank: Optional[float] = None,
) -> dict:
    """Compute Call/Put scores and per-component breakdowns.

    ind = dict from indicators.compute_all()
    weights = component weights dict (see DEFAULT_WEIGHTS)
    call_oi/put_oi/pcr/iv_rank may be None if options data not fetched.
    Returns {"call_score":..., "put_score":..., "call_components": {...}, "put_components": {...}}
    """
    price = ind["price"]
    ema20 = ind["ema20"]
    ema50 = ind["ema50"]
    macd_v = ind["macd"]
    macd_sig = ind["macd_signal"]
    rsi_v = ind["rsi"]
    atr_v = ind["atr"]
    atr_prev = ind["atr_prev"]
    volratio = ind["volratio"]
    resistance = ind["resistance"]
    support = ind["support"]

    W = weights

    # ----- Volume (same call & put) -----
    vol_call = _clamp_component(W["volume"] * _clamp(volratio / 1.5), W["volume"])
    vol_put = vol_call

    # ----- RSI -----
    w = W["rsi"]
    if 60 <= rsi_v <= 75:
        rsi_call = w
    elif 50 <= rsi_v < 60:
        rsi_call = w * (rsi_v - 50) / 10.0
    elif 75 < rsi_v <= 85:
        rsi_call = w * (85 - rsi_v) / 10.0
    else:
        rsi_call = 0.0
    rsi_call = _clamp_component(rsi_call, w)

    if rsi_v <= 40:
        rsi_put = w
    elif 40 < rsi_v <= 50:
        rsi_put = w * (50 - rsi_v) / 10.0
    else:
        rsi_put = 0.0
    rsi_put = _clamp_component(rsi_put, w)

    # ----- EMA20 / EMA50 -----
    ema20_call = W["ema20"] if price > ema20 else 0.0
    ema20_put = W["ema20"] if price < ema20 else 0.0
    ema50_call = W["ema50"] if price > ema50 else 0.0
    ema50_put = W["ema50"] if price < ema50 else 0.0

    # ----- MACD -----
    macd_call = W["macd"] if macd_v > macd_sig else 0.0
    macd_put = W["macd"] if macd_v < macd_sig else 0.0

    # ----- Breakout -----
    w = W["breakout"]
    if price > resistance:
        breakout_call = w
    elif price > resistance - 0.5 * atr_v:
        breakout_call = w * 0.5
    else:
        breakout_call = 0.0

    if price < support:
        breakout_put = w
    elif price < support + 0.5 * atr_v:
        breakout_put = w * 0.5
    else:
        breakout_put = 0.0

    # ----- ATR rising -----
    atr_call = W["atr"] if atr_v > atr_prev else 0.0
    atr_put = atr_call

    # ----- R/R -----
    w = W["rr"]
    if price >= resistance:
        rr_call = (price * 1.05 - price) / (1.5 * atr_v) if atr_v > 0 else 0.0
    else:
        rr_call = (resistance - price) / (1.5 * atr_v) if atr_v > 0 else 0.0
    if price <= support:
        rr_put = (price - price * 0.95) / (1.5 * atr_v) if atr_v > 0 else 0.0
    else:
        rr_put = (price - support) / (1.5 * atr_v) if atr_v > 0 else 0.0
    rr_call_s = _clamp_component(w * _clamp(rr_call / 2.0), w)
    rr_put_s = _clamp_component(w * _clamp(rr_put / 2.0), w)

    # ----- Options-derived (may be None) -----
    w_oi = W["oi"]
    if call_oi is not None and put_oi is not None and (call_oi + put_oi) > 0:
        call_frac = call_oi / (call_oi + put_oi)
        oi_call = _clamp_component(w_oi * _clamp((call_frac - 0.4) / 0.3), w_oi)
        oi_put = _clamp_component(w_oi * _clamp((0.6 - call_frac) / 0.3), w_oi)
    else:
        oi_call = 0.0
        oi_put = 0.0

    w_iv = W["iv_rank"]
    if iv_rank is not None:
        iv_call = _clamp_component(w_iv * (1.0 - iv_rank), w_iv)
        iv_put = iv_call
    else:
        iv_call = 0.0
        iv_put = 0.0

    w_pcr = W["pcr"]
    if pcr is not None:
        pcr_call = _clamp_component(w_pcr * _clamp((1.2 - pcr) / 0.8), w_pcr)
        pcr_put = _clamp_component(w_pcr * _clamp((pcr - 0.6) / 0.8), w_pcr)
    else:
        pcr_call = 0.0
        pcr_put = 0.0

    call_components = {
        "volume": round(vol_call, 2),
        "rsi": round(rsi_call, 2),
        "ema20": round(ema20_call, 2),
        "ema50": round(ema50_call, 2),
        "macd": round(macd_call, 2),
        "breakout": round(breakout_call, 2),
        "atr": round(atr_call, 2),
        "oi": round(oi_call, 2),
        "iv_rank": round(iv_call, 2),
        "pcr": round(pcr_call, 2),
        "rr": round(rr_call_s, 2),
    }
    put_components = {
        "volume": round(vol_put, 2),
        "rsi": round(rsi_put, 2),
        "ema20": round(ema20_put, 2),
        "ema50": round(ema50_put, 2),
        "macd": round(macd_put, 2),
        "breakout": round(breakout_put, 2),
        "atr": round(atr_put, 2),
        "oi": round(oi_put, 2),
        "iv_rank": round(iv_put, 2),
        "pcr": round(pcr_put, 2),
        "rr": round(rr_put_s, 2),
    }

    call_score = round(sum(call_components.values()), 2)
    put_score = round(sum(put_components.values()), 2)

    return {
        "call_score": call_score,
        "put_score": put_score,
        "call_components": call_components,
        "put_components": put_components,
    }


def verdict(call: float, put: float) -> str:
    if call >= 70 and call >= put:
        return "A+ CALL"
    if put >= 70:
        return "A+ PUT"
    if max(call, put) >= 56:
        return "watch"
    return "—"
