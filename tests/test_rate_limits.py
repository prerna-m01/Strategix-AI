"""Failed logins and AI questions are rate limited."""

import pytest
from fastapi.testclient import TestClient

from backend.app.api import ai, auth
from backend.app.auth.hashing import hash_password
from backend.app.core.rate_limit import SlidingWindowLimiter
from backend.app.database.session import get_db
from backend.app.main import app
from backend.app.models.user import User

EMAIL = "limits.user@example.com"
PASSWORD = "correct-horse-battery-staple"


@pytest.fixture
def client(sqlite_db):
    sqlite_db.add(
        User(full_name="Limits User", email=EMAIL, hashed_password=hash_password(PASSWORD),
             role="Analyst", is_active=True)
    )
    sqlite_db.commit()

    def override_get_db():
        yield sqlite_db

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app, raise_server_exceptions=False)
    finally:
        app.dependency_overrides.pop(get_db, None)


def _login(client, password=PASSWORD, email=EMAIL):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def test_limiter_blocks_after_limit_and_reports_wait():
    limiter = SlidingWindowLimiter(limit=2, window_seconds=60)

    assert limiter.hit("a") == 0
    assert limiter.hit("a") == 0
    assert 0 < limiter.hit("a") <= 60
    assert limiter.hit("b") == 0  # keys are independent


def test_limiter_forgets_events_outside_the_window(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr("backend.app.core.rate_limit.time.monotonic", lambda: now[0])
    limiter = SlidingWindowLimiter(limit=1, window_seconds=10)

    assert limiter.hit("a") == 0
    assert limiter.hit("a") > 0
    now[0] += 10
    assert limiter.hit("a") == 0


def test_repeated_failed_logins_are_locked_out_even_with_right_password(client, monkeypatch):
    monkeypatch.setattr(auth.failed_logins_per_account, "limit", 3)

    for _ in range(3):
        assert _login(client, password="wrong-password").status_code == 401

    response = _login(client)
    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0


def test_lockout_is_per_email_so_other_accounts_still_sign_in(client, monkeypatch):
    monkeypatch.setattr(auth.failed_logins_per_account, "limit", 2)

    for _ in range(2):
        _login(client, password="wrong", email="someone.else@example.com")

    assert _login(client).status_code == 200


def test_successful_login_resets_the_failure_count(client, monkeypatch):
    monkeypatch.setattr(auth.failed_logins_per_account, "limit", 3)

    _login(client, password="wrong")
    _login(client, password="wrong")
    assert _login(client).status_code == 200
    _login(client, password="wrong")
    _login(client, password="wrong")

    assert _login(client).status_code == 200


def test_too_many_failures_from_one_address_block_all_emails(client, monkeypatch):
    monkeypatch.setattr(auth.failed_logins_per_ip, "limit", 3)

    for n in range(3):
        _login(client, password="wrong", email=f"user{n}@example.com")

    assert _login(client).status_code == 429


def test_ai_questions_are_limited_per_user(client, monkeypatch):
    monkeypatch.setattr(ai.questions_per_minute, "limit", 2)
    _login(client)
    body = {"question": "What is Strategix AI?"}

    assert client.post("/api/v1/ai/knowledge/query", json=body).status_code == 200
    assert client.post("/api/v1/ai/decision/query", json=body).status_code == 200

    response = client.post("/api/v1/ai/knowledge/query", json=body)
    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0


def test_ai_daily_cap_applies(client, monkeypatch):
    monkeypatch.setattr(ai.questions_per_day, "limit", 1)
    _login(client)
    body = {"question": "What is Strategix AI?"}

    assert client.post("/api/v1/ai/knowledge/query", json=body).status_code == 200
    assert client.post("/api/v1/ai/knowledge/query", json=body).status_code == 429
