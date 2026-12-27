"""API tests for auth/me, the AI assistants, ML status, system status,
and error handling. The database dependency is overridden with the
isolated SQLite fixture, so the real JWT auth path is exercised without
touching the shared development database."""

import csv
from datetime import date

import pytest
from fastapi.testclient import TestClient

from backend.app.api import ai as ai_api
from backend.app.api import analytics as analytics_api
from backend.app.auth.hashing import hash_password
from backend.app.auth.jwt import create_access_token
from backend.app.config.settings import settings
from backend.app.database.session import get_db
from backend.app.etl.config import CAMPAIGN_RAW_FILE, COMPANY_RAW_FILE
from backend.app.main import app
from backend.app.models.business_kpi import BusinessKPI
from backend.app.models.campaign import Campaign
from backend.app.models.client import Client
from backend.app.models.company import Company
from backend.app.models.department import Department
from backend.app.models.project import Project
from backend.app.models.user import User

USER_EMAIL = "tester@strategix.local"
USER_PASSWORD = "correct horse battery staple"

NEW_PROTECTED_ROUTES = [
    ("get", "/api/v1/auth/me", None),
    ("post", "/api/v1/ai/knowledge/query", {"question": "What is Strategix AI?"}),
    ("post", "/api/v1/ai/decision/query", {"question": "What is Strategix AI?"}),
    ("get", "/api/v1/ml/campaign-revenue/status", None),
    ("get", "/api/v1/system/status", None),
]


@pytest.fixture
def api(sqlite_db):
    sqlite_db.add(
        User(
            full_name="Test User",
            email=USER_EMAIL,
            hashed_password=hash_password(USER_PASSWORD),
            role="Analyst",
            is_active=True,
        )
    )
    sqlite_db.commit()

    def override_get_db():
        yield sqlite_db

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app, raise_server_exceptions=False)
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def headers():
    return {"Authorization": f"Bearer {create_access_token({'sub': USER_EMAIL})}"}


def _seed_campaigns(db, count):
    company = Company(name="Fixture Co", industry="Retail", headquarters="h", ceo="c")
    db.add(company)
    db.flush()
    department = Department(name="Fixture Dept", company_id=company.id)
    db.add(department)
    db.flush()
    db.add(BusinessKPI(metric_name="Revenue", metric_value=42.0, unit="USD", year=2024,
                       department_id=department.id))
    client = Client(client_id="FX-C", company_id=company.id, client_name="c", industry="i",
                    contact_person="p", email="c@example.com", location="l",
                    contract_start_date=date(2024, 1, 1), annual_contract_value=1, status="active")
    db.add(client)
    db.flush()
    project = Project(project_id="FX-P", company_id=company.id, client_id=client.id,
                      project_name="Fixture Project", project_type="Brand", status="active",
                      start_date=date(2024, 1, 1), budget=1)
    db.add(project)
    db.flush()
    for number in range(count):
        budget = 1000 + number * 100
        db.add(Campaign(campaign_id=f"FX-{number}", project_id=project.id,
                        campaign_name=f"Fixture Campaign {number}",
                        campaign_type="Social" if number % 2 else "Search",
                        status="completed", start_date=date(2024, 1, 1), budget=budget,
                        revenue_generated=budget * (0.5 if number == 0 else 1.5)))
    db.commit()


# --------------------------------------------------------------------- auth


def test_login_accepts_special_use_local_domain(api):
    response = api.post("/api/v1/auth/login", json={"email": USER_EMAIL, "password": USER_PASSWORD})

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"


def test_login_rejects_wrong_password(api):
    response = api.post("/api/v1/auth/login", json={"email": USER_EMAIL, "password": "nope"})

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


@pytest.mark.parametrize(
    "body",
    [{}, {"email": USER_EMAIL}, {"email": "not-an-email", "password": "x"},
     {"email": USER_EMAIL, "password": ""}],
)
def test_login_rejects_malformed_requests(api, body):
    assert api.post("/api/v1/auth/login", json=body).status_code == 422


def test_me_returns_profile_without_password_hash(api, headers):
    response = api.get("/api/v1/auth/me", headers=headers)

    assert response.status_code == 200
    body = response.json()
    assert body["email"] == USER_EMAIL
    assert body["role"] == "Analyst"
    assert "hashed_password" not in body


@pytest.mark.parametrize("method,path,body", NEW_PROTECTED_ROUTES)
def test_new_routes_require_authentication(api, method, path, body):
    anonymous = getattr(api, method)(path, json=body) if body else getattr(api, method)(path)
    bad_token = (
        getattr(api, method)(path, json=body, headers={"Authorization": "Bearer garbage"})
        if body
        else getattr(api, method)(path, headers={"Authorization": "Bearer garbage"})
    )

    assert anonymous.status_code == 401
    assert bad_token.status_code == 401


# -------------------------------------------------------- knowledge (RAG)


def test_knowledge_query_answers_with_real_citations(api, headers):
    response = api.post("/api/v1/ai/knowledge/query", headers=headers,
                        json={"question": "What is Strategix AI?"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "answered"
    assert body["generator"] == "extractive"
    assert body["citations"]
    for citation in body["citations"]:
        assert citation["source_path"]
        assert citation["excerpt"]
    # Extractive: every answer line is quoted verbatim from a cited
    # excerpt (after its "[source > section]" prefix).
    for line in body["answer"].splitlines():
        quoted = line.split("] ", 1)[1]
        assert any(quoted in citation["excerpt"] for citation in body["citations"])
    assert body["indexed_document_count"] >= 1


def test_knowledge_query_reports_no_context(api, headers):
    response = api.post(
        "/api/v1/ai/knowledge/query",
        headers=headers,
        json={"question": "What is the capital of France and how many moons does Jupiter have?"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "no_context"
    assert body["answer"] is None
    assert body["citations"] == []


@pytest.mark.parametrize(
    "body",
    [{}, {"question": ""}, {"question": "   "}, {"question": 123},
     {"question": "x" * (settings.AI_MAX_QUESTION_LENGTH + 1)}],
)
def test_knowledge_query_rejects_invalid_questions(api, headers, body):
    assert api.post("/api/v1/ai/knowledge/query", headers=headers, json=body).status_code == 422


def test_knowledge_query_retrieval_failure_is_503_without_internals(api, headers, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("secret internal path C:/x")

    monkeypatch.setattr(ai_api, "build_knowledge_base", broken)

    response = api.post("/api/v1/ai/knowledge/query", headers=headers,
                        json={"question": "What is Strategix AI?"})

    assert response.status_code == 503
    assert "secret" not in response.text


# ------------------------------------------------------- decision (agents)


def test_decision_query_reports_steps_and_structured_report(api, headers, sqlite_db):
    _seed_campaigns(sqlite_db, 3)

    response = api.post("/api/v1/ai/decision/query", headers=headers,
                        json={"question": "How is campaign revenue versus budget?"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "answered"
    assert body["active_specialists"] == ["analytics"]
    steps = {step["name"]: step for step in body["steps"]}
    assert list(steps) == [
        "router", "analytics", "forecast", "knowledge",
        "finance", "marketing", "operations", "risk", "strategy", "synthesis",
    ]
    assert steps["analytics"]["ran"] is True
    assert steps["forecast"]["ran"] is False
    assert steps["forecast"]["status"] == "skipped"
    assert "no LLM" in body["synthesis_provider"]
    facts = " ".join(body["report"]["verified_facts"])
    assert "3 campaign(s) on record" in facts
    # Fixture Campaign 0 earns half its budget: flagged by the rules.
    assert any("Fixture Campaign 0" in rec for rec in body["report"]["recommendations"])


def test_decision_query_without_evidence_is_honest(api, headers):
    response = api.post("/api/v1/ai/decision/query", headers=headers,
                        json={"question": "xyzzy plugh qux"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "insufficient_evidence"
    assert body["final_answer"] is None
    assert body["citations"] == []
    # Only the knowledge search ran: the others cannot tell a question is off topic.
    assert body["active_specialists"] == ["knowledge"]


def test_decision_workflow_failure_is_503(api, headers, monkeypatch):
    def broken(question, db):
        raise RuntimeError("boom")

    monkeypatch.setattr(ai_api, "run_strategix_agent_query", broken)

    response = api.post("/api/v1/ai/decision/query", headers=headers, json={"question": "revenue?"})

    assert response.status_code == 503
    assert "boom" not in response.text


# ----------------------------------------------------------------------- ML


def test_ml_status_reports_insufficient_data_without_metrics(api, headers):
    response = api.get("/api/v1/ml/campaign-revenue/status", headers=headers)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "insufficient_data"
    assert body["row_count"] == 0
    assert body["metrics"] is None
    assert body["prediction_available"] is False
    assert "net_return" in body["excluded_columns"]


def test_ml_status_reports_real_metrics_when_enough_fixture_rows(api, headers, sqlite_db):
    _seed_campaigns(sqlite_db, 40)

    body = api.get("/api/v1/ml/campaign-revenue/status", headers=headers).json()

    assert body["status"] == "trained"
    assert body["row_count"] == 40
    assert body["metrics"]["n_test"] == 8
    assert body["metrics"]["n_train"] == 32
    assert body["baseline_metrics"]["n_test"] == 8
    # Estimates are offered exactly when the model beats the average.
    assert body["prediction_available"] is body["beats_baseline"]


def test_revenue_estimate_returns_a_range_for_known_inputs(api, headers, sqlite_db):
    _seed_campaigns(sqlite_db, 40)
    status_body = api.get("/api/v1/ml/campaign-revenue/status", headers=headers).json()
    assert status_body["beats_baseline"] is True
    assert status_body["feature_options"]["campaign_type"] == ["Search", "Social"]

    response = api.post(
        "/api/v1/ml/campaign-revenue/estimate",
        headers=headers,
        json={"budget": 3000, "campaign_type": "Search", "project_type": "Brand",
              "client_industry": "i"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["currency"] == "USD"
    assert 0 <= body["low"] <= body["estimate"] <= body["high"]


def test_revenue_estimate_rejects_unknown_channel(api, headers, sqlite_db):
    _seed_campaigns(sqlite_db, 40)

    response = api.post(
        "/api/v1/ml/campaign-revenue/estimate",
        headers=headers,
        json={"budget": 3000, "campaign_type": "Carrier pigeon", "project_type": "Brand",
              "client_industry": "i"},
    )

    assert response.status_code == 422
    assert "campaign type" in response.json()["detail"]


def test_revenue_estimate_unavailable_without_enough_data(api, headers, sqlite_db):
    _seed_campaigns(sqlite_db, 5)

    response = api.post(
        "/api/v1/ml/campaign-revenue/estimate",
        headers=headers,
        json={"budget": 3000, "campaign_type": "Search", "project_type": "Brand",
              "client_industry": "i"},
    )

    assert response.status_code == 409


# ------------------------------------------------------------------- system


def test_system_status_reports_counts_duplicates_and_etl_blocker(api, headers, sqlite_db):
    # Duplicate the company the source CSVs reference, so the data load
    # cannot tell which record they mean.
    with open(COMPANY_RAW_FILE, encoding="utf-8", newline="") as source:
        company_name = next(csv.DictReader(source))["name"]
    for _ in range(2):
        sqlite_db.add(Company(name=company_name, industry="i", headquarters="h", ceo="c"))
    sqlite_db.commit()

    response = api.get("/api/v1/system/status", headers=headers)

    assert response.status_code == 200
    body = response.json()
    assert body["database"] == "connected"
    assert body["table_row_counts"]["companies"] == 2
    assert body["duplicate_company_names"] == [company_name]
    assert body["etl"]["ready"] is False
    assert "departments" in body["etl"]["message"]
    assert body["demo_row_counts"]["campaigns"] == 0
    # Every source file is still validated and counted.
    with open(CAMPAIGN_RAW_FILE, encoding="utf-8", newline="") as source:
        expected_campaigns = sum(1 for _ in csv.DictReader(source))
    assert body["etl"]["source_record_counts"]["campaigns"] == expected_campaigns
    names = {feature["name"]: feature for feature in body["features"]}
    assert names["LLM provider"]["available"] is False
    assert names["Revenue prediction model"]["available"] is False


# ----------------------------------------------------- errors, health, CORS


def test_unhandled_errors_return_generic_500(api, headers, monkeypatch):
    class Exploding:
        def __init__(self, db):
            pass

        def headcount_by_department(self):
            raise RuntimeError("password=hunter2")

    monkeypatch.setattr(analytics_api, "AnalyticsService", Exploding)

    response = api.get("/api/v1/analytics/headcount-by-department", headers=headers)

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
    assert "hunter2" not in response.text


def test_liveness_does_not_need_the_database(api):
    assert api.get("/api/v1/health/live").json() == {"status": "alive"}


def test_cors_preflight_allows_vite_dev_origin(api):
    response = api.options(
        "/api/v1/auth/login",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
