"""Resend email alerts triggered when a watchlist ticker's verdict flips to A+.

On every scan finish, we compare the latest verdict against `last_alert_state`
per (user_id, symbol) and email the user if their watchlist ticker just crossed
into A+ CALL or A+ PUT.
"""
from __future__ import annotations
import asyncio
import logging
import os
from datetime import datetime, timezone

import resend

logger = logging.getLogger(__name__)

_INITED = False


def _init():
    global _INITED
    if _INITED:
        return
    key = os.environ.get("RESEND_API_KEY")
    if not key:
        logger.warning("RESEND_API_KEY missing — alerts disabled")
        return
    resend.api_key = key
    _INITED = True


def _sender() -> str:
    return os.environ.get("SENDER_EMAIL", "A+ Scanner <onboarding@resend.dev>")


async def send_alert_email(to: str, subject: str, html: str) -> dict:
    _init()
    if not _INITED:
        return {"sent": False, "reason": "resend not configured"}
    params = {"from": _sender(), "to": [to], "subject": subject, "html": html}
    try:
        r = await asyncio.to_thread(resend.Emails.send, params)
        return {"sent": True, "id": r.get("id")}
    except Exception as e:
        logger.warning(f"resend send failed: {e}")
        return {"sent": False, "reason": str(e)}


def _row_html(rows: list[dict], verdict_label: str) -> str:
    if not rows:
        return ""
    color = "#10b981" if verdict_label == "A+ CALL" else "#f59e0b"
    tr = "".join(
        f"<tr><td style='padding:6px 10px;font-family:monospace;font-weight:700;color:#e4e4e7;'>{r['symbol']}</td>"
        f"<td style='padding:6px 10px;font-family:monospace;color:#a1a1aa;text-align:right;'>{r.get('price','—')}</td>"
        f"<td style='padding:6px 10px;font-family:monospace;color:{color};text-align:right;font-weight:700;'>{r.get('score','—')}</td></tr>"
        for r in rows
    )
    return f"""
    <div style='margin:16px 0;'>
      <div style='color:{color};font-weight:700;font-size:12px;letter-spacing:0.15em;text-transform:uppercase;margin-bottom:6px;font-family:monospace;'>{verdict_label}</div>
      <table style='width:100%;border-collapse:collapse;background:#09090b;border:1px solid #27272a;border-radius:6px;overflow:hidden;'>
        <thead>
          <tr style='background:#18181b;'>
            <th style='padding:6px 10px;text-align:left;color:#71717a;font-size:10px;text-transform:uppercase;letter-spacing:0.1em;font-family:monospace;'>Ticker</th>
            <th style='padding:6px 10px;text-align:right;color:#71717a;font-size:10px;text-transform:uppercase;letter-spacing:0.1em;font-family:monospace;'>Price</th>
            <th style='padding:6px 10px;text-align:right;color:#71717a;font-size:10px;text-transform:uppercase;letter-spacing:0.1em;font-family:monospace;'>Score</th>
          </tr>
        </thead>
        <tbody>{tr}</tbody>
      </table>
    </div>
    """


def build_alert_email(user_name: str, calls: list[dict], puts: list[dict]) -> tuple[str, str]:
    subj_bits = []
    if calls: subj_bits.append(f"{len(calls)} A+ CALL")
    if puts: subj_bits.append(f"{len(puts)} A+ PUT")
    subject = f"A+ Scanner — {', '.join(subj_bits)} on your watchlist"

    body = f"""
    <div style='background:#09090b;padding:24px;color:#e4e4e7;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;'>
      <div style='max-width:560px;margin:0 auto;'>
        <div style='display:flex;align-items:center;gap:10px;margin-bottom:20px;'>
          <div style='width:6px;height:22px;background:#10b981;border-radius:2px;'></div>
          <div>
            <div style='font-size:20px;font-weight:900;letter-spacing:-0.02em;'>A+ SCANNER</div>
            <div style='font-size:10px;color:#71717a;text-transform:uppercase;letter-spacing:0.15em;font-family:monospace;'>Watchlist alert</div>
          </div>
        </div>
        <p style='color:#a1a1aa;font-size:13px;line-height:1.55;'>Hi {user_name or 'trader'} — a scan just finished and one or more tickers on your watchlist crossed the A+ threshold.</p>
        {_row_html(calls, 'A+ CALL')}
        {_row_html(puts, 'A+ PUT')}
        <p style='color:#71717a;font-size:11px;line-height:1.55;margin-top:24px;padding-top:12px;border-top:1px solid #27272a;'>Heuristic score — ranks how many technical/options conditions align. Research & education only, not financial advice.</p>
      </div>
    </div>
    """
    return subject, body


async def process_alerts_for_scan(db, results: list[dict]) -> dict:
    """After a scan finishes, dispatch alerts to opted-in users."""
    by_sym = {r["symbol"]: r for r in results if not r.get("error")}

    prefs_cursor = db.alert_prefs.find({"enabled": True}, {"_id": 0})
    sent_count = 0
    users_notified = 0

    async for pref in prefs_cursor:
        user_id = pref["user_id"]
        email = pref.get("email")
        threshold = float(pref.get("threshold", 70.0))
        if not email:
            continue

        watch_cursor = db.watchlist.find({"user_id": user_id}, {"_id": 0})
        watchlist = [d["symbol"] async for d in watch_cursor]
        if not watchlist:
            continue

        # last-state per (user, symbol) — only alert on NEW transitions
        state_doc = await db.alert_state.find_one({"user_id": user_id}, {"_id": 0}) or {"states": {}}
        states = state_doc.get("states", {})

        new_calls, new_puts = [], []
        for sym in watchlist:
            row = by_sym.get(sym)
            if not row:
                continue
            prev = states.get(sym, {}).get("verdict")
            v = row.get("verdict")
            score_val = row["call_score"] if v == "A+ CALL" else row["put_score"] if v == "A+ PUT" else None
            trigger = (v == "A+ CALL" and (row["call_score"] >= threshold) and prev != "A+ CALL") \
                      or (v == "A+ PUT" and (row["put_score"] >= threshold) and prev != "A+ PUT")
            states[sym] = {"verdict": v, "call": row["call_score"], "put": row["put_score"]}
            if not trigger:
                continue
            entry = {"symbol": sym, "price": round(row.get("price", 0), 2), "score": round(score_val or 0, 1)}
            if v == "A+ CALL": new_calls.append(entry)
            elif v == "A+ PUT": new_puts.append(entry)

        # persist state
        await db.alert_state.update_one(
            {"user_id": user_id},
            {"$set": {"user_id": user_id, "states": states, "updated_at": datetime.now(timezone.utc).isoformat()}},
            upsert=True,
        )

        if new_calls or new_puts:
            user = await db.users.find_one({"user_id": user_id}, {"_id": 0}) or {}
            subject, body = build_alert_email(user.get("name") or "trader", new_calls, new_puts)
            res = await send_alert_email(email, subject, body)
            if res.get("sent"):
                sent_count += 1
                users_notified += 1
                await db.alert_log.insert_one({
                    "user_id": user_id, "email": email, "calls": new_calls, "puts": new_puts,
                    "sent_at": datetime.now(timezone.utc).isoformat(), "resend_id": res.get("id"),
                })
            else:
                # Revert state for the tickers we tried to alert on so the next scan retries
                for c in new_calls + new_puts:
                    prev_state = (state_doc.get("states", {}) or {}).get(c["symbol"], {})
                    if prev_state:
                        states[c["symbol"]] = prev_state
                    else:
                        states.pop(c["symbol"], None)
                await db.alert_state.update_one(
                    {"user_id": user_id},
                    {"$set": {"states": states}},
                    upsert=True,
                )

    return {"emails_sent": sent_count, "users_notified": users_notified}
