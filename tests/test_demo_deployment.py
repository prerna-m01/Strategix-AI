"""Demo deployment: database URL handling, demo seeding, read-only viewers."""

import pytest
from fastapi.testclient import TestClient

from backend.app.auth.hashing import hash_password
from backend.app.auth.jwt import create_access_token
from backend.app.config.settings import Settings, settings
from backend.app.database.session import get_db
from backend.app.etl import prepare_demo as prepare_module
from backend.app.main import app
from backend.app.models.company import Company
from backend.app.models.user import User


@pytest.mark.parametrize(
    "given",
    ["postgres://u:p@host:5432/db", "postgresql://u:p@host:5432/db", "postgresql+psycopg://u:p@host:5432/db"],
)
def test_database_url_uses_psycopg_driver(given):
    parsed = Settings(DATABASE_URL=given, SECRET_KEY="x" * 32)

    assert parsed.DATABASE_URL == "postgresql+psycopg://u:p@host:5432/db"


def test_prepare_demo_loads_data_once_and_creates_a_viewer(sqlite_db, monkeypatch):
    calls = []

    def fake_etl(db):
        calls.append(1)
        db.add(Company(name="Corvane Group", industry="i", headquarters="h", ceo="c"))
        db.commit()
        return {"companies": 1}

    monkeypatch.setattr(prepare_module, "run_etl_pipeline", fake_etl)
    monkeypatch.setattr(settings, "DEMO_USER_EMAIL", "demo@example.com")
    monkeypatch.setattr(settings, "DEMO_USER_PASSWORD", "demo-password")

    first = prepare_module.prepare_demo(sqlite_db)
    second = prepare_module.prepare_demo(sqlite_db)

    assert first["data_loaded"] and first["demo_user_created"]
    assert not second["data_loaded"] and not second["demo_user_created"]
    assert calls == [1]
    user = sqlite_db.query(User).filter(User.email == "demo@example.com").one()
    assert user.role == "Viewer"


@pytest.fixture
def viewer_client(sqlite_db):
    sqlite_db.add(User(full_name="Viewer", email="viewer@example.com",
                       hashed_password=hash_password("pw-123456"), role="Viewer", is_active=True))
    sqlite_db.commit()

    def override_get_db():
        yield sqlite_db

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app, raise_server_exceptions=False)
    client.headers["Authorization"] = f"Bearer {create_access_token({'sub': 'viewer@example.com'})}"
    try:
        yield client
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_viewer_can_read(viewer_client):
    assert viewer_client.get("/api/v1/companies/").status_code == 200
    assert viewer_client.get("/api/v1/analytics/headcount-by-department").status_code == 200


def test_viewer_can_ask_questions(viewer_client):
    response = viewer_client.post("/api/v1/ai/knowledge/query", json={"question": "What is Strategix AI?"})

    assert response.status_code == 200


def test_viewer_cannot_change_records(viewer_client):
    response = viewer_client.post(
        "/api/v1/companies/",
        json={"name": "Sneaky Co", "industry": "x", "headquarters": "y", "ceo": "z"},
    )

    assert response.status_code == 403
    assert "not change" in response.json()["detail"]
