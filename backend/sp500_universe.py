"""Fetch current S&P 500 constituents. Wikipedia primary, GitHub CSV fallback."""
import io
import logging
import requests
import pandas as pd

logger = logging.getLogger(__name__)

WIKI_URL = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
CSV_URL = "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv"
UA = {"User-Agent": "Mozilla/5.0 (compatible; APlusScanner/1.0)"}


def _normalize(symbol: str) -> str:
    # yfinance uses "-" instead of "." (e.g. BRK.B -> BRK-B)
    return symbol.strip().replace(".", "-").upper()


def fetch_sp500() -> list[dict]:
    """Return list of {symbol, name, sector} dicts."""
    # Try Wikipedia first
    try:
        r = requests.get(WIKI_URL, headers=UA, timeout=15)
        r.raise_for_status()
        tables = pd.read_html(io.StringIO(r.text))
        df = tables[0]
        # Wikipedia columns: Symbol, Security, GICS Sector, ...
        rows = []
        for _, row in df.iterrows():
            sym = _normalize(str(row.get("Symbol", "")))
            name = str(row.get("Security", "")).strip()
            sector = str(row.get("GICS Sector", "")).strip()
            if sym:
                rows.append({"symbol": sym, "name": name, "sector": sector})
        if len(rows) >= 400:
            logger.info(f"Fetched {len(rows)} S&P500 tickers from Wikipedia")
            return rows
    except Exception as e:
        logger.warning(f"Wikipedia S&P500 fetch failed: {e}")

    # Fallback: GitHub CSV
    try:
        r = requests.get(CSV_URL, timeout=15)
        r.raise_for_status()
        df = pd.read_csv(io.StringIO(r.text))
        rows = []
        for _, row in df.iterrows():
            sym = _normalize(str(row.get("Symbol", "")))
            name = str(row.get("Name", "")).strip()
            sector = str(row.get("Sector", "")).strip()
            if sym:
                rows.append({"symbol": sym, "name": name, "sector": sector})
        logger.info(f"Fetched {len(rows)} S&P500 tickers from GitHub CSV")
        return rows
    except Exception as e:
        logger.error(f"Both S&P500 sources failed: {e}")
        return []
