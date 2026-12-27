"""Only admins can change data; every endpoint that serves data needs a login."""
import re

import pytest
from fastapi.testclient import TestClient

from backend.app.auth.jwt import create_access_token
from backend.app.database.session import get_db
from backend.app.main import app
from backend.app.models.user import User

PUBLIC = {
    "/",
    "/api/v1/auth/login",
    "/api/v1/auth/logout",
    "/api/v1/health/",
    "/api/v1/health/live",
}
READ_ONLY_POSTS = ("/api/v1/ai/", "/api/v1/ml/campaign-revenue/estimate")

# Taken from the API itself, so endpoints added later are covered too.
ENDPOINTS = [
    (method.upper(), re.sub(r"{[^}]+}", "999999", path))
    for path, operations in app.openapi()["paths"].items()
    if path not in PUBLIC
    for method in operations
]
WRITES = [
    (method, path)
    for method, path in ENDPOINTS
    if method != "GET" and not path.startswith(READ_ONLY_POSTS)
]


@pytest.fixture
def client(sqlite_db):
    for role in ("Admin", "Analyst", "Viewer"):
        sqlite_db.add(
            User(
                full_name=role,
                email=f"{role.lower()}@example.com",
                hashed_password="not-used",
                role=role,
                is_active=True,
            )
        )
    sqlite_db.commit()
    app.dependency_overrides[get_db] = lambda: sqlite_db
    try:
        yield TestClient(app, raise_server_exceptions=False)
    finally:
        app.dependency_overrides.pop(get_db, None)


def _as(role):
    token = create_access_token({"sub": f"{role.lower()}@example.com"})
    return {"Authorization": f"Bearer {token}"}


def test_write_endpoints_were_found():
    assert ("POST", "/api/v1/departments/") in WRITES
    assert len(WRITES) >= 10


@pytest.mark.parametrize(("method", "path"), ENDPOINTS)
def test_endpoints_require_a_login(client, method, path):
    assert client.request(method, path, json={}).status_code == 401


@pytest.mark.parametrize("role", ["Analyst", "Viewer"])
@pytest.mark.parametrize(("method", "path"), WRITES)
def test_non_admins_cannot_write(client, role, method, path):
    assert client.request(method, path, json={}, headers=_as(role)).status_code == 403


@pytest.mark.parametrize(("method", "path"), WRITES)
def test_admins_pass_the_role_check(client, method, path):
    # The empty body / unknown id is then rejected as 422 / 404.
    response = client.request(method, path, json={}, headers=_as("Admin"))
    assert response.status_code in (404, 422)


def test_admin_can_create_and_analyst_can_read(client):
    company = {"name": "Acme", "industry": "Software", "country": "India", "headquarters": "Goa", "ceo": "A. Person"}
    created = client.post("/api/v1/companies/", json=company, headers=_as("Admin"))
    assert created.status_code in (200, 201), created.text

    listed = client.get("/api/v1/companies/", headers=_as("Analyst"))
    assert listed.status_code == 200
    assert [c["name"] for c in listed.json()] == ["Acme"]
