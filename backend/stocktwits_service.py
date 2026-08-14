"""Best-effort StockTwits sentiment fetch. Degrades gracefully."""
import logging
import requests

logger = logging.getLogger(__name__)

URL = "https://api.stocktwits.com/api/2/streams/symbol/{sym}.json"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; APlusScanner/1.0)"}


def fetch_sentiment(symbol: str) -> dict:
    """Returns {available, bullish, bearish, total, pct_bullish, messages(list)}."""
    try:
        # yfinance-normalized symbols use '-' but stocktwits uses '.'
        st_sym = symbol.replace("-", ".")
        r = requests.get(URL.format(sym=st_sym), headers=HEADERS, timeout=8)
        if r.status_code != 200:
            return {"available": False, "reason": f"HTTP {r.status_code}"}
        data = r.json()
        msgs = data.get("messages", []) or []
        bullish = 0
        bearish = 0
        recent = []
        for m in msgs[:30]:
            ent = (m.get("entities") or {}).get("sentiment") or {}
            basic = ent.get("basic")
            if basic == "Bullish":
                bullish += 1
            elif basic == "Bearish":
                bearish += 1
            recent.append({
                "body": (m.get("body") or "")[:280],
                "created_at": m.get("created_at"),
                "sentiment": basic,
                "user": (m.get("user") or {}).get("username"),
            })
        total_rated = bullish + bearish
        pct_bullish = round(100 * bullish / total_rated, 1) if total_rated > 0 else None
        return {
            "available": True,
            "bullish": bullish,
            "bearish": bearish,
            "total_rated": total_rated,
            "total_msgs": len(msgs),
            "pct_bullish": pct_bullish,
            "messages": recent[:10],
        }
    except Exception as e:
        logger.warning(f"StockTwits fetch failed for {symbol}: {e}")
        return {"available": False, "reason": str(e)}
