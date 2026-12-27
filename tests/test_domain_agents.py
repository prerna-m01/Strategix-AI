"""Finance, marketing, operations and risk specialists, and the strategy step."""
from datetime import UTC, date, datetime, timedelta

import pytest

from backend.app.agents.domain import (
    DOMAIN_TOOLS,
    DomainToolResult,
    run_domain_tool,
    run_strategy_step,
)
from backend.app.agents.graph import run_strategix_agent_query
from backend.app.agents.router import DOMAINS, classify_query, route_query
from backend.app.models.business_kpi import BusinessKPI
from backend.app.models.campaign import Campaign
from backend.app.models.client import Client
from backend.app.models.company import Company
from backend.app.models.department import Department
from backend.app.models.employee import Employee
from backend.app.models.project import Project
from backend.app.services.recommendations import Recommendation


@pytest.fixture
def business(sqlite_db):
    db = sqlite_db
    company = Company(name="Acme", industry="i", headquarters="h", ceo="c")
    db.add(company)
    db.flush()
    sales = Department(name="Sales", description="", company_id=company.id)
    legal = Department(name="Legal", description="", company_id=company.id)
    client = Client(
        client_id="C1", company_id=company.id, client_name="Harbor", industry="Retail",
        contact_person="p", email="p@example.com", location="l", contract_start_date=date(2024, 1, 1),
        contract_end_date=datetime.now(UTC).date() + timedelta(days=60), annual_contract_value=5000,
    )
    former = Client(
        client_id="C2", company_id=company.id, client_name="Gone", industry="Retail",
        contact_person="p", email="g@example.com", location="l", contract_start_date=date(2020, 1, 1),
        annual_contract_value=9999, status="inactive",
    )
    db.add_all([sales, legal, client, former])
    db.flush()
    for number in (1, 2):
        db.add(
            Employee(
                employee_id=f"E{number}", full_name="n", email=f"e{number}@example.com",
                department_id=sales.id, job_title="t", location="l", employment_type="Full-Time",
                hire_date=date(2024, 1, 1), annual_salary=1000,
            )
        )
    for code, status in (("P1", "active"), ("P2", "on_hold")):
        db.add(
            Project(
                project_id=code, company_id=company.id, client_id=client.id, project_name=code,
                project_type="t", status=status, start_date=date(2024, 1, 1), budget=1,
            )
        )
    db.flush()
    for code, channel, revenue in (("K1", "Email", 300), ("K2", "TV", 40)):
        db.add(
            Campaign(
                campaign_id=code, project_id=1, campaign_name=f"{channel} push", campaign_type=channel,
                status="completed", start_date=date(2024, 1, 1), budget=100, revenue_generated=revenue,
            )
        )
    for metric, unit, before, after in (
        ("Revenue", "USD", 200, 150), ("Operating Margin", "%", 10, 12), ("Headcount", "count", 3, 2),
    ):
        for year, value in ((2024, before), (2025, after)):
            db.add(BusinessKPI(metric_name=metric, metric_value=value, unit=unit, year=year, department_id=sales.id))
    db.commit()
    return db


def _facts(result):
    assert result.status == "ok", result.message
    return " ".join(result.facts)


def _actions(result):
    return [item.action for item in result.recommendations]


def test_finance_reads_money_kpis_contracts_and_salaries(business):
    result = run_domain_tool("finance", business)
    facts = _facts(result)

    assert "Revenue in 2025: 150 USD in total" in facts
    assert "Active client contracts are worth 5,000 USD a year (1 client(s))" in facts
    assert "Yearly salaries add up to about 2,000 USD" in facts
    assert "Headcount" not in facts
    # Falling headcount is not a finance matter.
    assert _actions(result) == ["Find out why this went down: Revenue, Sales."]


def test_marketing_compares_channels(business):
    result = run_domain_tool("marketing", business)

    assert "earned 1.70 USD for every 1 USD spent; 1 of 2" in _facts(result)
    assert "Email 3.00, TV 0.40" in _facts(result)
    assert _actions(result) == [
        "Cut or rework spending on TV.",
        "Give Email a larger share of the campaign budget.",
        "Review the finished campaigns that lost money (1), starting with TV push.",
    ]


def test_operations_reads_headcount_and_project_stages(business):
    result = run_domain_tool("operations", business)

    assert "2 employee(s) in 2 department(s); the largest is Sales with 2" in _facts(result)
    assert "2 project(s) by stage: 1 active, 1 on hold" in _facts(result)
    assert any("Record the staff" in action for action in _actions(result))
    assert any("on hold (1)" in action for action in _actions(result))


def test_risk_reports_every_alert_rule(business):
    result = run_domain_tool("risk", business)

    facts = _facts(result)
    for title in ("Contracts to renew", "Yearly results that went down", "lost money", "no employees"):
        assert title in facts
    assert "Start renewal talks with Harbor." in _actions(result)


def test_risk_says_when_nothing_is_wrong(sqlite_db):
    company = Company(name="Acme", industry="i", headquarters="h", ceo="c")
    sqlite_db.add(company)
    sqlite_db.flush()
    sqlite_db.add(
        Client(
            client_id="C1", company_id=company.id, client_name="Harbor", industry="Retail",
            contact_person="p", email="p@example.com", location="l",
            contract_start_date=date(2024, 1, 1), annual_contract_value=1,
        )
    )
    sqlite_db.commit()
    assert run_domain_tool("risk", sqlite_db).facts == ["No alert rule matched the current records."]


@pytest.mark.parametrize("name", DOMAINS)
def test_no_records_is_no_data_not_an_answer(sqlite_db, name):
    result = run_domain_tool(name, sqlite_db)
    assert (result.status, result.facts, result.recommendations) == ("no_data", [], [])


@pytest.mark.parametrize("name", DOMAINS)
def test_a_failing_specialist_reports_an_error(monkeypatch, sqlite_db, name):
    def broken(db):
        raise RuntimeError("simulated failure")

    monkeypatch.setitem(DOMAIN_TOOLS, name, broken)
    result = run_domain_tool(name, sqlite_db)
    assert result.status == "error"
    assert "simulated failure" in result.message


def test_strategy_ranks_and_deduplicates_and_ignores_failures():
    shared = Recommendation("Medium", "Do B.", "r")
    result = run_strategy_step({
        "finance": DomainToolResult("ok", "", ["f"], [Recommendation("Low", "Do C.", "r"), shared]),
        "risk": DomainToolResult("ok", "", ["f"], [shared, Recommendation("High", "Do A.", "r")]),
        "marketing": DomainToolResult("error", "broken"),
    })
    assert [item.action for item in result.recommendations] == ["Do A.", "Do B.", "Do C."]
    assert result.message == "Combined finance, risk into 3 prioritised recommendation(s)."


def test_strategy_has_nothing_to_say_without_findings():
    assert run_strategy_step({"risk": DomainToolResult("no_data", "")}).status == "no_data"


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("What is our profit margin?", {"finance", "strategy"}),
        ("Which marketing channels work best?", {"marketing", "strategy"}),
        ("How is staffing?", {"operations", "strategy"}),
        ("What are our biggest risks?", {"risk", "strategy"}),
        ("What should we prioritise next?", {*DOMAINS, "strategy"}),
        ("What is Strategix AI?", {"knowledge"}),
    ],
)
def test_routing_by_keyword(question, expected):
    assert classify_query(question) == expected


def test_claude_can_choose_the_strategy_step():
    class Provider:
        def generate_json(self, *args):
            return {"specialists": ["strategy", "made-up"]}

    assert route_query("Plan next year", Provider()) == ({*DOMAINS, "strategy"}, "claude")


def test_a_strategy_question_runs_every_domain_and_separates_the_report(business):
    result = run_strategix_agent_query("What should we prioritise next?", business)

    assert result.status == "answered"
    ran = [step["name"] for step in result.steps if step["ran"]]
    assert ran == ["router", *DOMAINS, "strategy", "synthesis"]
    report = result.report
    assert {fact.split(":")[0] for fact in report["verified_facts"]} == {
        "Finance", "Marketing", "Operations", "Risk",
    }
    assert report["recommendations"][0].startswith("High priority: ")
    assert report["predictions"] == []
    assert report["retrieved_evidence"] == []
    assert "Cut or rework spending on TV." in result.final_answer


@pytest.mark.parametrize(
    "question",
    ["What is the weather in Paris tomorrow?", "Who won the football match?", "xyzzy plugh qux"],
)
def test_unsupported_questions_are_not_answered_even_with_data(business, question):
    result = run_strategix_agent_query(question, business)
    assert result.status == "insufficient_evidence"
    assert result.final_answer is None


def test_a_domain_question_without_records_is_insufficient_evidence(sqlite_db):
    result = run_strategix_agent_query("What are our biggest risks?", sqlite_db)
    assert result.status == "insufficient_evidence"
    assert result.report["recommendations"] == []
