from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_business_kpi_api_requires_authentication():
    response = client.get(
        "/api/v1/business-kpis/"
    )

    assert response.status_code == 401