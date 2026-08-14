# A+ S&P 500 Call/Put Scanner — PRD

## Original problem statement
Build a web app that computes a weighted 0–100 A+ Call and A+ Put score for every S&P 500 stock on demand, shows them in a sortable dashboard, and lets user click any ticker to see its price charts, fundamentals, a component-by-component score breakdown, and StockTwits sentiment.

## User choices
- Database: MongoDB
- Universe: Full S&P 500
- StockTwits sentiment: best-effort, degrade gracefully
- Scheduler / alerts: skipped
- Design: design agent guidelines (dark theme, IBM Plex Mono + Inter)

## Architecture
- Backend: FastAPI + Motor (Mongo). Modules: `indicators.py`, `scoring.py`, `sp500_universe.py`, `scan_service.py`, `options_service.py`, `stocktwits_service.py`, `server.py`.
- Frontend: React + Shadcn UI + Recharts. Pages: `Scanner` + `TickerDetailSheet`.
- yfinance batched download (`period=1y`, chunk 50, `threads=True`) → 500 tickers in ~25s.
- Options components (OI, IVR, PCR) fetched **lazily** on ticker detail open.
- IV Rank stored per-ticker per-day in Mongo `iv_history`; needs ≥20 readings.
- Cache in `scan_cache` collection; settings in `settings` collection.

## Endpoints
- GET  /api/                      — health
- GET  /api/universe              — S&P 500 list + sectors
- GET  /api/weights, PUT /api/weights
- POST /api/scan/run              — start background scan
- GET  /api/scan/status           — progress
- GET  /api/scan/results          — cached results
- GET  /api/ticker/{sym}          — full detail (candles + full score + options + fundamentals)
- GET  /api/sentiment/{sym}       — StockTwits

## Implemented (2026-02)
- Full scanner dashboard, sortable table, verdict pills, filters (verdict, sector), search
- Refresh button with progress bar & last-updated timestamp
- Ticker detail Sheet: candlestick+EMA overlays, volume, MACD, RSI sub-charts, score breakdown (11 × Call/Put), fundamentals, StockTwits sentiment, options snapshot
- Settings dialog with editable weights (must total 100)
- Persistent disclaimer banner
- Emergent-managed Google Auth: /login page, AuthCallback (session_id hash exchange), httpOnly cookie session_token, /api/auth/{session,me,logout}, ProtectedRoute gating /scanner, UserMenu in header with sign-out
- Personal Watchlist: star column, `/api/watchlist` CRUD, "Watchlist only" filter toggle, star also in detail sheet header
- Nightly Auto Scan: APScheduler CronTrigger mon-fri at 14:00 UTC (env: SCAN_CRON_HOUR/MINUTE); `/api/scheduler/status` exposes next_run; header shows next-run timestamp
- Alert Emails: Resend integration; `/api/watchlist/alerts` GET/PUT prefs; on every scan-finish, watchlist tickers that just transitioned to A+ CALL/PUT trigger a Resend email; alert_state persists to avoid duplicate sends; failed sends revert state so next scan retries
- Backtest Panel: `/api/backtest/{sym}` walk-forward scoring across ~2y of history, aggregate 5/10/20-day forward-return stats for A+ CALL and A+ PUT days; renders on ticker detail sheet

## Backlog / next
- P1 Watchlist / favorites + CSV export
- P1 Nightly scheduled scan (APScheduler) to pre-warm cache
- P2 Telegram / email alerts on A+ threshold crossing
- P2 Historical scan snapshots (compare day-over-day)
- P2 Backtest tab: how many prior A+ CALLs were up/down N days later
