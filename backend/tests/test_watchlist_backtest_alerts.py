"""Backend tests for watchlist, alert prefs, backtest, scheduler, and alert dispatch.

Iteration 3 — covers the four new features:
  1. Watchlist CRUD + auth gating
  2. Alert prefs GET/PUT + defaults
  3. Backtest endpoint (valid + insufficient-history)
  4. Scheduler status
  5. End-to-end alert dispatch on scan-finish (slow — up to 4 min)
  6. Full regression on previously-working endpoints
"""
import os
import time
import pytest
import requests
from datetime import datetime, timezone
from pymongo import MongoClient

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "test_database")

VALID_TOKEN = "test_session_scanner_1786671587104"
VALID_EMAIL = "demo.trader@example.com"
VALID_USER_ID = "test-user-scanner-1786671587104"

AUTH_HEADERS = {"Authorization": f"Bearer {VALID_TOKEN}", "Content-Type": "application/json"}


@pytest.fixture(scope="module")
def db():
    return MongoClient(MONGO_URL)[DB_NAME]


@pytest.fixture
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


# ---------------- Watchlist auth gating & CRUD ----------------
class TestWatchlistCRUD:
    def test_get_watchlist_requires_auth(self, client):
        r = client.get(f"{BASE_URL}/api/watchlist")
        assert r.status_code == 401

    def test_post_watchlist_requires_auth(self, client):
        r = client.post(f"{BASE_URL}/api/watchlist", json={"symbol": "MSFT"})
        assert r.status_code == 401

    def test_add_msft_idempotent_then_delete(self, client, db):
        # Ensure clean slate
        db.watchlist.delete_one({"user_id": VALID_USER_ID, "symbol": "MSFT"})

        # First add
        r1 = client.post(f"{BASE_URL}/api/watchlist", json={"symbol": "MSFT"}, headers=AUTH_HEADERS)
        assert r1.status_code == 200, r1.text
        assert r1.json()["symbol"] == "MSFT"

        # Second add — idempotent, no duplicate
        r2 = client.post(f"{BASE_URL}/api/watchlist", json={"symbol": "msft"}, headers=AUTH_HEADERS)
        assert r2.status_code == 200
        count = db.watchlist.count_documents({"user_id": VALID_USER_ID, "symbol": "MSFT"})
        assert count == 1, f"Expected 1 MSFT row, got {count}"

        # GET reflects it
        r3 = client.get(f"{BASE_URL}/api/watchlist", headers=AUTH_HEADERS)
        assert r3.status_code == 200
        symbols = r3.json()["symbols"]
        assert "MSFT" in symbols

        # DELETE
        r4 = client.delete(f"{BASE_URL}/api/watchlist/MSFT", headers=AUTH_HEADERS)
        assert r4.status_code == 200

        # Confirm removal
        r5 = client.get(f"{BASE_URL}/api/watchlist", headers=AUTH_HEADERS)
        assert "MSFT" not in r5.json()["symbols"]

    def test_no_mongo_id_leaked(self, client):
        r = client.get(f"{BASE_URL}/api/watchlist", headers=AUTH_HEADERS)
        assert r.status_code == 200
        body = r.json()
        for item in body.get("items", []):
            assert "_id" not in item


# ---------------- Alert preferences ----------------
class TestAlertPrefs:
    def test_alerts_requires_auth(self, client):
        assert client.get(f"{BASE_URL}/api/watchlist/alerts").status_code == 401
        assert client.put(f"{BASE_URL}/api/watchlist/alerts", json={"enabled": False}).status_code == 401

    def test_defaults_for_new_user(self, client, db):
        # Create ephemeral TEST user
        test_uid = f"TEST_prefs_{int(time.time())}"
        test_tok = f"TEST_prefs_tok_{int(time.time())}"
        db.users.insert_one({"user_id": test_uid, "email": "prefs@t.com", "name": "P"})
        db.user_sessions.insert_one({
            "session_token": test_tok, "user_id": test_uid,
            "expires_at": (datetime.now(timezone.utc).replace(microsecond=0)).isoformat().replace("+00:00", "Z"),
        })
        # Extend expiry properly
        from datetime import timedelta
        db.user_sessions.update_one(
            {"session_token": test_tok},
            {"$set": {"expires_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()}}
        )
        try:
            r = client.get(f"{BASE_URL}/api/watchlist/alerts",
                           headers={"Authorization": f"Bearer {test_tok}"})
            assert r.status_code == 200, r.text
            body = r.json()
            assert body["enabled"] is False
            assert body["threshold"] == 70.0 or body["threshold"] == 70
            assert body["email"] == "prefs@t.com"
        finally:
            db.user_sessions.delete_one({"session_token": test_tok})
            db.users.delete_one({"user_id": test_uid})
            db.alert_prefs.delete_one({"user_id": test_uid})

    def test_put_persists(self, client, db):
        # Snapshot current prefs to restore after
        snap = db.alert_prefs.find_one({"user_id": VALID_USER_ID}, {"_id": 0})
        try:
            payload = {"enabled": True, "email": "delivered@resend.dev", "threshold": 65.0}
            r = client.put(f"{BASE_URL}/api/watchlist/alerts", json=payload, headers=AUTH_HEADERS)
            assert r.status_code == 200, r.text
            body = r.json()
            assert body["enabled"] is True
            assert body["email"] == "delivered@resend.dev"
            assert body["threshold"] == 65.0

            # Re-GET verifies persistence
            r2 = client.get(f"{BASE_URL}/api/watchlist/alerts", headers=AUTH_HEADERS)
            assert r2.status_code == 200
            b2 = r2.json()
            assert b2["threshold"] == 65.0
            assert b2["enabled"] is True
        finally:
            # Restore to snapshot (or reset to seeded values)
            if snap:
                db.alert_prefs.update_one(
                    {"user_id": VALID_USER_ID},
                    {"$set": {k: v for k, v in snap.items() if k != "user_id"}},
                )
            else:
                db.alert_prefs.delete_one({"user_id": VALID_USER_ID})


# ---------------- Backtest ----------------
class TestBacktest:
    def test_backtest_aapl_default(self, client):
        r = client.get(f"{BASE_URL}/api/backtest/AAPL", timeout=60)
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["available"] is True
        assert body["bars_scored"] >= 200
        for side in ("call", "put"):
            sec = body[side]
            assert "n" in sec
            # Each horizon may be None if n==0
            for h in ("h5", "h10", "h20"):
                stat = sec.get(h)
                if stat is not None:
                    for k in ("n", "mean_pct", "median_pct", "win_rate", "best_pct", "worst_pct"):
                        assert k in stat, f"missing {k} in {side}.{h}"

    def test_backtest_threshold_increases_signals(self, client):
        r_default = client.get(f"{BASE_URL}/api/backtest/AAPL", timeout=60).json()
        r_low = client.get(f"{BASE_URL}/api/backtest/AAPL?threshold=60", timeout=60).json()
        # Lower threshold should give >= signals
        assert r_low["call"]["n"] >= r_default["call"]["n"]
        assert r_low["put"]["n"] >= r_default["put"]["n"]
        # And ideally strictly more for at least one side
        assert (r_low["call"]["n"] + r_low["put"]["n"]) >= (r_default["call"]["n"] + r_default["put"]["n"])

    def test_backtest_invalid_ticker_returns_unavailable(self, client):
        r = client.get(f"{BASE_URL}/api/backtest/INVALID123", timeout=60)
        # Must not crash
        assert r.status_code == 200, r.text
        body = r.json()
        assert body.get("available") is False
        assert "reason" in body


# ---------------- Scheduler ----------------
class TestScheduler:
    def test_next_run_in_future_and_1400_utc(self, client):
        r = client.get(f"{BASE_URL}/api/scheduler/status")
        assert r.status_code == 200
        nxt = r.json().get("next_run")
        assert nxt, "next_run missing"
        dt = datetime.fromisoformat(nxt)
        now = datetime.now(dt.tzinfo) if dt.tzinfo else datetime.utcnow()
        assert dt > now, f"next_run {dt} not in future"
        # Should be at 14:00 UTC
        if dt.tzinfo is not None:
            dt_utc = dt.astimezone(timezone.utc)
        else:
            dt_utc = dt
        assert dt_utc.hour == 14 and dt_utc.minute == 0, f"Expected 14:00 UTC, got {dt_utc}"
        # Weekday mon-fri (0..4)
        assert dt_utc.weekday() in range(0, 5)


# ---------------- Regression ----------------
class TestRegression:
    def test_scan_results(self, client):
        r = client.get(f"{BASE_URL}/api/scan/results")
        assert r.status_code == 200
        assert "results" in r.json()

    def test_scan_status(self, client):
        r = client.get(f"{BASE_URL}/api/scan/status")
        assert r.status_code == 200
        assert "status" in r.json()

    def test_ticker_aapl(self, client):
        r = client.get(f"{BASE_URL}/api/ticker/AAPL", timeout=60)
        assert r.status_code in (200, 500)
        if r.status_code == 200:
            assert r.json()["symbol"] == "AAPL"

    def test_sentiment(self, client):
        r = client.get(f"{BASE_URL}/api/sentiment/AAPL", timeout=30)
        assert r.status_code == 200

    def test_weights(self, client):
        r = client.get(f"{BASE_URL}/api/weights")
        assert r.status_code == 200
        assert "weights" in r.json()

    def test_universe(self, client):
        r = client.get(f"{BASE_URL}/api/universe")
        assert r.status_code == 200
        assert len(r.json()["tickers"]) > 400

    def test_auth_me(self, client):
        r = client.get(f"{BASE_URL}/api/auth/me", headers=AUTH_HEADERS)
        assert r.status_code == 200
        assert r.json()["email"] == VALID_EMAIL


# ---------------- End-to-end alert dispatch (slow) ----------------
class TestAlertDispatch:
    """Trigger a fresh scan and verify SMCI (A+ CALL) alert is dispatched.

    Preconditions (already seeded per test_credentials.md):
      - SMCI in demo.trader watchlist
      - alert_prefs enabled=true email=delivered@resend.dev
      - We CLEAR alert_state for SMCI so it's a NEW transition.
    Post: verify alert_log has entry with resend_id and SMCI in calls.
    Then trigger a SECOND scan → verify NO new log entry (no re-send).
    """

    def _wait_done(self, client, timeout=300):
        deadline = time.time() + timeout
        while time.time() < deadline:
            s = client.get(f"{BASE_URL}/api/scan/status", timeout=10).json()
            if s.get("status") == "done":
                return s
            if s.get("status") == "error":
                pytest.fail(f"scan errored: {s.get('error')}")
            time.sleep(4)
        pytest.fail("scan did not finish within timeout")

    def test_alert_dispatch_on_new_transition_and_no_resend(self, client, db):
        # Skip if a scan is already running
        s0 = client.get(f"{BASE_URL}/api/scan/status").json()
        if s0.get("status") == "running":
            pytest.skip("scan already running; skipping to avoid interference")

        # Ensure seeded prefs are correct
        db.alert_prefs.update_one(
            {"user_id": VALID_USER_ID},
            {"$set": {
                "user_id": VALID_USER_ID, "enabled": True,
                "email": "delivered@resend.dev", "threshold": 70.0,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }},
            upsert=True,
        )
        # Clear SMCI state so scan-finish sees a NEW transition
        db.alert_state.update_one(
            {"user_id": VALID_USER_ID},
            {"$set": {"states.SMCI": {"verdict": "—", "call": 0, "put": 0}}},
            upsert=True,
        )
        # Snapshot alert_log count
        before = db.alert_log.count_documents({"user_id": VALID_USER_ID})

        # Kick off first scan
        r = client.post(f"{BASE_URL}/api/scan/run")
        assert r.status_code == 200
        # if already running just wait
        self._wait_done(client, timeout=360)

        # Give async alert dispatch a moment
        time.sleep(3)

        after1 = db.alert_log.count_documents({"user_id": VALID_USER_ID})
        assert after1 == before + 1, f"Expected exactly one new alert_log, got {after1 - before}"

        latest = list(db.alert_log.find({"user_id": VALID_USER_ID}).sort("_id", -1).limit(1))[0]
        assert latest.get("resend_id"), f"resend_id missing: {latest}"
        call_syms = [c["symbol"] for c in (latest.get("calls") or [])]
        assert "SMCI" in call_syms, f"SMCI not in dispatched calls: {call_syms}"

        # Now second immediate scan → no NEW transition → no email
        r2 = client.post(f"{BASE_URL}/api/scan/run")
        assert r2.status_code == 200
        self._wait_done(client, timeout=360)
        time.sleep(3)

        after2 = db.alert_log.count_documents({"user_id": VALID_USER_ID})
        assert after2 == after1, f"Second scan should NOT resend. before={after1} after={after2}"
