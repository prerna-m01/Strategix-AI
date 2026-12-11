"""Browser sessions use an HttpOnly cookie, not a token in localStorage."""

import pytest
from fastapi.testclient import TestClient

from backend.app.auth.hashing import hash_password
from backend.app.config.settings import settings
from backend.app.database.session import get_db
from backend.app.main import app
from backend.app.models.user import User

EMAIL = "cookie.user@example.com"
PASSWORD = "correct-horse-battery-staple"


@pytest.fixture
def client(sqlite_db):
    sqlite_db.add(
        User(full_name="Cookie User", email=EMAIL, hashed_password=hash_password(PASSWORD),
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


def _login(client):
    return client.post("/api/v1/auth/login", json={"email": EMAIL, "password": PASSWORD})


def test_login_sets_an_httponly_strict_cookie(client):
    response = _login(client)

    assert response.status_code == 200
    cookie = response.headers["set-cookie"]
    assert cookie.startswith(f"{settings.SESSION_COOKIE_NAME}=")
    assert "HttpOnly" in cookie
    assert "SameSite=strict" in cookie
    assert "Path=/api" in cookie


def test_cookie_alone_authenticates_requests(client):
    _login(client)

    response = client.get("/api/v1/auth/me")  # no Authorization header

    assert response.status_code == 200
    assert response.json()["email"] == EMAIL


def test_logout_clears_the_session(client):
    _login(client)

    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401


def test_no_cookie_and_no_token_is_unauthorized(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


def test_bad_cookie_is_rejected(client):
    client.cookies.set(settings.SESSION_COOKIE_NAME, "not-a-jwt", path="/api")

    assert client.get("/api/v1/auth/me").status_code == 401
