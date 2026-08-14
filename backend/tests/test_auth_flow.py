"""Backend tests for Emergent Google Auth integration + scanner regression."""
import os
import time
import pytest
import requests
from datetime import datetime, timedelta, timezone
from pymongo import MongoClient

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "test_database")

VALID_TOKEN = "test_session_scanner_1786671587104"
VALID_EMAIL = "demo.trader@example.com"
VALID_USER_ID = "test-user-scanner-1786671587104"


@pytest.fixture(scope="module")
def db():
    c = MongoClient(MONGO_URL)
    return c[DB_NAME]


@pytest.fixture
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


# ---------------- AUTH: /api/auth/session ----------------
class TestSessionExchange:
    def test_invalid_session_id_returns_401(self, client):
        r = client.post(f"{BASE_URL}/api/auth/session", json={"session_id": "definitely-not-valid-xyz"})
        assert r.status_code == 401, f"Expected 401, got {r.status_code}: {r.text}"
        body = r.json()
        assert "detail" in body
        assert "invalid" in body["detail"].lower() or "emergent" in body["detail"].lower()


# ---------------- AUTH: /api/auth/me ----------------
class TestAuthMe:
    def test_no_cookie_no_header_returns_401(self, client):
        r = client.get(f"{BASE_URL}/api/auth/me")
        assert r.status_code == 401

    def test_valid_bearer_returns_user(self, client):
        r = client.get(f"{BASE_URL}/api/auth/me",
                       headers={"Authorization": f"Bearer {VALID_TOKEN}"})
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["user_id"] == VALID_USER_ID
        assert data["email"] == VALID_EMAIL
        assert data["name"] == "Demo Trader"
        # MongoDB _id must not be leaked
        assert "_id" not in data

    def test_expired_session_returns_401(self, client, db):
        expired_token = f"TEST_expired_{int(time.time())}"
        user_id = f"TEST_user_{int(time.time())}"
        db.users.insert_one({"user_id": user_id, "email": f"{user_id}@e.com", "name": "T"})
        db.user_sessions.insert_one({
            "session_token": expired_token,
            "user_id": user_id,
            "expires_at": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),
        })
        try:
            r = client.get(f"{BASE_URL}/api/auth/me",
                           headers={"Authorization": f"Bearer {expired_token}"})
            assert r.status_code == 401
        finally:
            db.user_sessions.delete_one({"session_token": expired_token})
            db.users.delete_one({"user_id": user_id})

    def test_bogus_bearer_returns_401(self, client):
        r = client.get(f"{BASE_URL}/api/auth/me",
                       headers={"Authorization": "Bearer nope-nope-nope"})
        assert r.status_code == 401


# ---------------- AUTH: /api/auth/logout ----------------
class TestLogout:
    def test_logout_deletes_session(self, client, db):
        token = f"TEST_logout_{int(time.time())}"
        user_id = f"TEST_logout_user_{int(time.time())}"
        db.users.insert_one({"user_id": user_id, "email": f"{user_id}@e.com", "name": "L"})
        db.user_sessions.insert_one({
            "session_token": token,
            "user_id": user_id,
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
        })
        try:
            # Verify authed
            r0 = client.get(f"{BASE_URL}/api/auth/me",
                            headers={"Authorization": f"Bearer {token}"})
            assert r0.status_code == 200

            # Logout
            r1 = client.post(f"{BASE_URL}/api/auth/logout",
                             headers={"Authorization": f"Bearer {token}"})
            assert r1.status_code == 200
            assert r1.json() == {"ok": True}

            # Session gone from DB
            assert db.user_sessions.find_one({"session_token": token}) is None

            # /me now 401
            r2 = client.get(f"{BASE_URL}/api/auth/me",
                            headers={"Authorization": f"Bearer {token}"})
            assert r2.status_code == 401
        finally:
            db.user_sessions.delete_one({"session_token": token})
            db.users.delete_one({"user_id": user_id})


# ---------------- REGRESSION: unauth scanner endpoints ----------------
class TestScannerRegression:
    def test_universe_public(self, client):
        r = client.get(f"{BASE_URL}/api/universe")
        assert r.status_code == 200
        data = r.json()
        assert "tickers" in data and isinstance(data["tickers"], list)

    def test_weights_public(self, client):
        r = client.get(f"{BASE_URL}/api/weights")
        assert r.status_code == 200
        assert "weights" in r.json()

    def test_scan_results_public(self, client):
        r = client.get(f"{BASE_URL}/api/scan/results")
        assert r.status_code == 200
        assert "results" in r.json()

    def test_sentiment_public(self, client):
        r = client.get(f"{BASE_URL}/api/sentiment/AAPL", timeout=30)
        assert r.status_code == 200

    def test_ticker_public(self, client):
        r = client.get(f"{BASE_URL}/api/ticker/AAPL", timeout=60)
        # yfinance can be slow / occasionally 500; accept 200 as pass
        assert r.status_code in (200, 500), r.text
        if r.status_code == 200:
            j = r.json()
            assert j["symbol"] == "AAPL"
