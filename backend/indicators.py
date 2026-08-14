"""Pure technical indicator functions using pandas/numpy."""
import pandas as pd
import numpy as np


def ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def macd(close: pd.Series):
    ema12 = ema(close, 12)
    ema26 = ema(close, 26)
    macd_line = ema12 - ema26
    signal = ema(macd_line, 9)
    return macd_line, signal


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    # Wilder's smoothing: alpha = 1/period
    avg_gain = gain.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    prev_close = close.shift(1)
    tr = pd.concat(
        [high - low, (high - prev_close).abs(), (low - prev_close).abs()],
        axis=1,
    ).max(axis=1)
    return tr.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()


def compute_all(df: pd.DataFrame) -> dict | None:
    """Compute indicators for one ticker's OHLCV frame. Returns dict of latest values or None if insufficient data."""
    if df is None or len(df) < 60:
        return None
    df = df.dropna(subset=["Close"]).copy()
    if len(df) < 60:
        return None

    close = df["Close"]
    high = df["High"]
    low = df["Low"]
    volume = df["Volume"]

    ema20 = ema(close, 20)
    ema50 = ema(close, 50)
    macd_line, macd_signal = macd(close)
    rsi14 = rsi(close, 14)
    atr14 = atr(high, low, close, 14)

    vol_avg20 = volume.rolling(20).mean()
    volratio = float(volume.iloc[-1] / vol_avg20.iloc[-1]) if vol_avg20.iloc[-1] > 0 else 0.0

    # resistance = highest High of the prior 20 bars EXCLUDING today
    resistance = float(high.iloc[-21:-1].max())
    support = float(low.iloc[-21:-1].min())

    atr_today = float(atr14.iloc[-1])
    atr_prev = float(atr14.iloc[-6])  # 5 bars ago

    return {
        "price": float(close.iloc[-1]),
        "ema20": float(ema20.iloc[-1]),
        "ema50": float(ema50.iloc[-1]),
        "macd": float(macd_line.iloc[-1]),
        "macd_signal": float(macd_signal.iloc[-1]),
        "rsi": float(rsi14.iloc[-1]),
        "atr": atr_today,
        "atr_prev": atr_prev,
        "volratio": volratio,
        "resistance": resistance,
        "support": support,
    }
