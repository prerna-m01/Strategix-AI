"""Every stored amount has a currency, and currencies are never mixed."""
from datetime import date

import pandas as pd
import pytest
from pydantic import ValidationError

from backend.app.agents.report import build_report
from backend.app.agents.tools import run_analytics_tool
from backend.app.core.currency import format_measure, format_money, normalize_currency
from backend.app.etl.transformers import add_currency
from backend.app.ml.features import extract_campaign_revenue_dataset
from backend.app.models.campaign import Campaign
from backend.app.models.client import Client
from backend.app.models.company import Company
from backend.app.models.department import Department
from backend.app.models.employee import Employee
from backend.app.models.project import Project
from backend.app.rag.business_data import build_business_document
from backend.app.schemas.campaign import CampaignCreate
from backend.app.services.analytics_service import AnalyticsService


def _seed(db):
    """One client with a USD and a EUR project, each with one campaign."""
    company = Company(name="Acme", industry="i", headquarters="h", ceo="c")
    db.add(company)
    db.flush()
    team = Department(name="Sales", description="", company_id=company.id)
    client = Client(
        client_id="C1", company_id=company.id, client_name="Euro Client", industry="Retail",
        contact_person="p", email="p@example.com", location="Paris",
        contract_start_date=date(2024, 1, 1), annual_contract_value=5000, currency="EUR",
    )
    db.add_all([team, client])
    db.flush()
    for code, currency, budget, revenue in (("A", "USD", 100, 150), ("B", "EUR", 1000, 900)):
        db.add(
            Employee(
                employee_id=code, full_name=code, email=f"{code}@example.com", department_id=team.id,
                job_title="t", location="l", employment_type="Full-Time",
                hire_date=date(2024, 1, 1), annual_salary=budget, currency=currency,
            )
        )
        project = Project(
            project_id=code, company_id=company.id, client_id=client.id, project_name=f"Project {code}",
            project_type="t", status="active", start_date=date(2024, 1, 1), budget=budget, currency=currency,
        )
        db.add(project)
        db.flush()
        db.add(
            Campaign(
                campaign_id=code, project_id=project.id, campaign_name=f"Campaign {code}",
                campaign_type="Email", status="completed", start_date=date(2024, 1, 1),
                budget=budget, revenue_generated=revenue, currency=currency,
            )
        )
    db.commit()


def test_format_money_shows_the_code_and_cents_only_when_needed():
    assert format_money(1_250_000, "USD") == "1,250,000 USD"
    assert format_money(12.5, "EUR") == "12.50 EUR"


def test_format_measure_writes_each_unit_its_own_way():
    assert format_measure(20.9, "%") == "20.9%"
    assert format_measure(84.0, "count") == "84"
    assert format_measure(53_300_000.0, "USD") == "53,300,000 USD"


def test_currency_codes_are_normalized_and_checked():
    assert normalize_currency(" eur ") == "EUR"
    with pytest.raises(ValueError, match="Unknown currency code"):
        normalize_currency("XXQ")


def test_amounts_default_to_usd(sqlite_db):
    company = Company(name="Acme", industry="i", headquarters="h", ceo="c")
    sqlite_db.add(company)
    sqlite_db.flush()
    client = Client(
        client_id="C1", company_id=company.id, client_name="n", industry="i", contact_person="p",
        email="e", location="l", contract_start_date=date(2024, 1, 1), annual_contract_value=1,
    )
    sqlite_db.add(client)
    sqlite_db.commit()
    assert client.currency == "USD"


def test_api_rejects_an_unknown_currency():
    values = {
        "campaign_id": "C", "project_id": 1, "campaign_name": "n", "campaign_type": "t",
        "status": "planned", "start_date": "2024-01-01", "budget": 1, "revenue_generated": 0,
    }
    assert CampaignCreate(**values).currency == "USD"
    with pytest.raises(ValidationError, match="Unknown currency code"):
        CampaignCreate(**values, currency="ZZZ")


def test_import_reads_currency_and_defaults_blank_or_missing_ones():
    rows = pd.DataFrame({"budget": [1, 2, 3], "currency": ["eur", None, " "]})
    add_currency(rows)
    assert list(rows["currency"]) == ["EUR", "USD", "USD"]

    without_column = pd.DataFrame({"budget": [1]})
    add_currency(without_column)
    assert list(without_column["currency"]) == ["USD"]


def test_import_stops_on_an_unknown_currency():
    with pytest.raises(ValueError, match="Unknown currency code"):
        add_currency(pd.DataFrame({"budget": [1], "currency": ["dollars"]}))


def test_analytics_never_adds_up_different_currencies(sqlite_db):
    _seed(sqlite_db)
    service = AnalyticsService(sqlite_db)

    assert [(row["currency"], row["average_salary"]) for row in service.average_salary_by_department()] == [
        ("EUR", 1000.0), ("USD", 100.0),
    ]
    [client] = service.client_project_summary()
    assert client["project_count"] == 2
    assert client["total_project_budget"] is None
    assert client["currency"] is None
    assert {row["campaign_code"]: row["currency"] for row in service.campaign_budget_vs_revenue()} == {
        "A": "USD", "B": "EUR",
    }


def test_report_totals_each_currency_separately(sqlite_db):
    _seed(sqlite_db)
    report = build_report({"analytics_result": run_analytics_tool(sqlite_db)})
    facts = " ".join(report["verified_facts"])

    assert "total budget 100 USD" in facts
    assert "total budget 1,000 EUR" in facts
    assert "1,100" not in facts
    assert any("900 EUR" in item for item in report["recommendations"])


def test_knowledge_text_names_the_currency(sqlite_db):
    _seed(sqlite_db)
    text = build_business_document(sqlite_db).text
    assert "annual contract value 5,000 EUR" in text
    assert "budget 100 USD; revenue generated 150 USD" in text


def test_revenue_model_learns_from_usd_campaigns_only(sqlite_db):
    _seed(sqlite_db)
    assert list(extract_campaign_revenue_dataset(sqlite_db)["campaign_code"]) == ["A"]
