"""Opt-in, clearly labelled synthetic demo data for local development.

Never runs automatically. Invoke explicitly from the repository root:

    uv run python -m backend.app.etl.demo_seed            # dry run: shows what would be added
    uv run python -m backend.app.etl.demo_seed --apply    # inserts missing demo rows
    uv run python -m backend.app.etl.demo_seed --remove   # deletes ONLY demo rows

Why this exists: the real case-study CSVs in datasets/raw cannot
currently be loaded into the local database because it contains
several pre-existing companies that share the name "Publicis Groupe",
which the ETL (correctly) refuses to guess between. Rather than delete
or merge those rows, this provides a separate, distinguishable data
set so the dashboard can be exercised.

Guarantees:
- Every row belongs to the company DEMO_COMPANY_NAME, or carries a
  business code starting with DEMO_PREFIX (employees, clients,
  projects, campaigns), so it can never be mistaken for real data and
  /api/v1/system/status can report its presence.
- Idempotent: existing demo rows are skipped, never updated.
- Never modifies or deletes any non-demo row.
- Values are generated deterministically (fixed seed) and are
  synthetic. They are not business facts.
- Fewer campaigns than the ML pipeline's MIN_TRAINING_ROWS, on
  purpose: demo data must not make the revenue model look trained.
"""

import argparse
import random
from datetime import date, timedelta

from sqlalchemy.orm import Session

from backend.app.ml.config import MIN_TRAINING_ROWS
from backend.app.models.business_kpi import BusinessKPI
from backend.app.models.campaign import Campaign
from backend.app.models.client import Client
from backend.app.models.company import Company
from backend.app.models.department import Department
from backend.app.models.employee import Employee
from backend.app.models.project import Project

DEMO_PREFIX = "DEMO-"
DEMO_COMPANY_NAME = "Strategix Demo Co (synthetic demo data)"
DEMO_EMAIL_DOMAIN = "demo.example.com"

SEED = 2026

DEPARTMENTS = [
    ("Creative", "Synthetic demo department."),
    ("Media", "Synthetic demo department."),
    ("Data & Analytics", "Synthetic demo department."),
    ("Client Services", "Synthetic demo department."),
]

JOB_TITLES = ["Analyst", "Manager", "Strategist", "Designer", "Engineer"]
LOCATIONS = ["London", "New York", "Paris", "Singapore"]
CLIENT_INDUSTRIES = ["Retail", "Finance", "Healthcare", "Automotive", "Travel"]
PROJECT_TYPES = ["Brand Strategy", "Performance Media", "Digital Transformation"]
CAMPAIGN_TYPES = ["Social Media", "Search", "Content Marketing", "Video"]
KPI_METRICS = [("Revenue", "USD"), ("Client Retention Rate", "%")]
KPI_YEARS = [2022, 2023, 2024, 2025]

EMPLOYEE_COUNT = 24
CLIENT_COUNT = 5
PROJECT_COUNT = 8
CAMPAIGN_COUNT = 12

assert CAMPAIGN_COUNT < MIN_TRAINING_ROWS, (
    "Demo data must stay below the ML training minimum."
)


def _code(kind: str, number: int) -> str:
    return f"{DEMO_PREFIX}{kind}-{number:03d}"


def _get_demo_company(db: Session) -> Company | None:
    matches = db.query(Company).filter(Company.name == DEMO_COMPANY_NAME).all()

    if len(matches) > 1:
        raise RuntimeError(
            f"Found {len(matches)} companies named {DEMO_COMPANY_NAME!r}; "
            "refusing to guess which one is the demo company."
        )

    return matches[0] if matches else None


def build_demo_plan() -> dict[str, list[dict]]:
    """Deterministically generates the demo records (no DB access)."""
    rng = random.Random(SEED)

    employees = []
    for number in range(1, EMPLOYEE_COUNT + 1):
        department = DEPARTMENTS[(number - 1) % len(DEPARTMENTS)][0]
        employees.append(
            {
                "employee_id": _code("EMP", number),
                "full_name": f"Demo Employee {number:03d}",
                "email": f"employee{number:03d}@{DEMO_EMAIL_DOMAIN}",
                "department": department,
                "job_title": rng.choice(JOB_TITLES),
                "location": rng.choice(LOCATIONS),
                "employment_type": "Full-Time",
                "hire_date": date(2019, 1, 1) + timedelta(days=rng.randint(0, 2000)),
                "annual_salary": rng.randrange(45_000, 160_000, 1_000),
            }
        )

    clients = []
    for number in range(1, CLIENT_COUNT + 1):
        start = date(2021, 1, 1) + timedelta(days=rng.randint(0, 900))
        clients.append(
            {
                "client_id": _code("CLI", number),
                "client_name": f"Demo Client {number:03d}",
                "industry": CLIENT_INDUSTRIES[(number - 1) % len(CLIENT_INDUSTRIES)],
                "contact_person": f"Demo Contact {number:03d}",
                "email": f"client{number:03d}@{DEMO_EMAIL_DOMAIN}",
                "location": rng.choice(LOCATIONS),
                "contract_start_date": start,
                "contract_end_date": None,
                "annual_contract_value": rng.randrange(400_000, 3_000_000, 10_000),
                "status": "active",
            }
        )

    projects = []
    for number in range(1, PROJECT_COUNT + 1):
        start = date(2023, 1, 1) + timedelta(days=rng.randint(0, 700))
        status = rng.choice(["active", "active", "completed", "planned"])
        projects.append(
            {
                "project_id": _code("PRJ", number),
                "client_id": _code("CLI", (number - 1) % CLIENT_COUNT + 1),
                "project_name": f"Demo Project {number:03d}",
                "description": "Synthetic demo project.",
                "project_type": rng.choice(PROJECT_TYPES),
                "status": status,
                "start_date": start,
                "end_date": start + timedelta(days=300) if status == "completed" else None,
                "budget": rng.randrange(200_000, 1_500_000, 10_000),
            }
        )

    campaigns = []
    for number in range(1, CAMPAIGN_COUNT + 1):
        project = projects[(number - 1) % PROJECT_COUNT]
        budget = rng.randrange(40_000, 400_000, 5_000)
        status = "planned" if project["status"] == "planned" else rng.choice(
            ["active", "completed"]
        )
        revenue = 0 if status == "planned" else round(budget * rng.uniform(0.6, 2.2), -3)
        campaigns.append(
            {
                "campaign_id": _code("CMP", number),
                "project_id": project["project_id"],
                "campaign_name": f"Demo Campaign {number:03d}",
                "campaign_type": rng.choice(CAMPAIGN_TYPES),
                "status": status,
                "start_date": project["start_date"] + timedelta(days=14),
                "end_date": None,
                "budget": budget,
                "revenue_generated": revenue,
            }
        )

    kpis = []
    for department, _ in DEPARTMENTS:
        revenue = rng.randrange(2_000_000, 9_000_000, 100_000)
        retention = rng.uniform(80, 95)
        for year in KPI_YEARS:
            revenue = round(revenue * rng.uniform(0.95, 1.15), -4)
            retention = min(99.0, max(70.0, retention + rng.uniform(-2.5, 2.5)))
            kpis.append(
                {"department": department, "metric_name": "Revenue", "unit": "USD",
                 "year": year, "metric_value": float(revenue)}
            )
            kpis.append(
                {"department": department, "metric_name": "Client Retention Rate", "unit": "%",
                 "year": year, "metric_value": round(retention, 1)}
            )

    return {
        "employees": employees,
        "clients": clients,
        "projects": projects,
        "campaigns": campaigns,
        "business_kpis": kpis,
    }


def seed_demo_data(db: Session, apply: bool = False) -> dict[str, int]:
    """Adds whichever demo rows are missing. With apply=False nothing
    is written and the counts describe what *would* be added."""
    plan = build_demo_plan()
    added = {
        "companies": 0,
        "departments": 0,
        "employees": 0,
        "clients": 0,
        "projects": 0,
        "campaigns": 0,
        "business_kpis": 0,
    }

    company = _get_demo_company(db)
    if company is None:
        added["companies"] = 1
        company = Company(
            name=DEMO_COMPANY_NAME,
            industry="Synthetic demo data",
            headquarters="N/A (synthetic)",
            ceo="N/A (synthetic)",
        )
        db.add(company)
        db.flush()

    departments = {
        department.name: department
        for department in db.query(Department).filter(Department.company_id == company.id)
    }
    for name, description in DEPARTMENTS:
        if name not in departments:
            added["departments"] += 1
            department = Department(name=name, description=description, company_id=company.id)
            db.add(department)
            db.flush()
            departments[name] = department

    for record in plan["employees"]:
        if db.query(Employee).filter(Employee.employee_id == record["employee_id"]).first():
            continue
        added["employees"] += 1
        values = {key: value for key, value in record.items() if key != "department"}
        db.add(Employee(**values, department_id=departments[record["department"]].id))

    clients = {}
    for record in plan["clients"]:
        existing = db.query(Client).filter(Client.client_id == record["client_id"]).first()
        if existing is None:
            added["clients"] += 1
            existing = Client(**record, company_id=company.id)
            db.add(existing)
            db.flush()
        clients[record["client_id"]] = existing

    projects = {}
    for record in plan["projects"]:
        existing = db.query(Project).filter(Project.project_id == record["project_id"]).first()
        if existing is None:
            added["projects"] += 1
            values = {key: value for key, value in record.items() if key != "client_id"}
            existing = Project(
                **values,
                company_id=company.id,
                client_id=clients[record["client_id"]].id,
            )
            db.add(existing)
            db.flush()
        projects[record["project_id"]] = existing

    for record in plan["campaigns"]:
        if db.query(Campaign).filter(Campaign.campaign_id == record["campaign_id"]).first():
            continue
        added["campaigns"] += 1
        values = {key: value for key, value in record.items() if key != "project_id"}
        db.add(Campaign(**values, project_id=projects[record["project_id"]].id))

    for record in plan["business_kpis"]:
        department = departments[record["department"]]
        exists = (
            db.query(BusinessKPI)
            .filter(
                BusinessKPI.department_id == department.id,
                BusinessKPI.metric_name == record["metric_name"],
                BusinessKPI.year == record["year"],
            )
            .first()
        )
        if exists:
            continue
        added["business_kpis"] += 1
        db.add(
            BusinessKPI(
                metric_name=record["metric_name"],
                metric_value=record["metric_value"],
                unit=record["unit"],
                year=record["year"],
                department_id=department.id,
            )
        )

    if apply:
        db.commit()
    else:
        db.rollback()

    return added


def remove_demo_data(db: Session) -> dict[str, int]:
    """Deletes only rows that belong to the demo data set."""
    removed = {}
    prefix = f"{DEMO_PREFIX}%"

    removed["campaigns"] = (
        db.query(Campaign).filter(Campaign.campaign_id.like(prefix)).delete(synchronize_session=False)
    )
    removed["projects"] = (
        db.query(Project).filter(Project.project_id.like(prefix)).delete(synchronize_session=False)
    )
    removed["clients"] = (
        db.query(Client).filter(Client.client_id.like(prefix)).delete(synchronize_session=False)
    )
    removed["employees"] = (
        db.query(Employee).filter(Employee.employee_id.like(prefix)).delete(synchronize_session=False)
    )

    company = _get_demo_company(db)
    removed["business_kpis"] = 0
    removed["departments"] = 0
    removed["companies"] = 0

    if company is not None:
        department_ids = [
            department.id
            for department in db.query(Department).filter(Department.company_id == company.id)
        ]
        if department_ids:
            removed["business_kpis"] = (
                db.query(BusinessKPI)
                .filter(BusinessKPI.department_id.in_(department_ids))
                .delete(synchronize_session=False)
            )
            remaining_employees = (
                db.query(Employee).filter(Employee.department_id.in_(department_ids)).count()
            )
            if remaining_employees:
                raise RuntimeError(
                    "Non-demo employees reference demo departments; refusing to remove them."
                )
            removed["departments"] = (
                db.query(Department)
                .filter(Department.id.in_(department_ids))
                .delete(synchronize_session=False)
            )
        if db.query(Client).filter(Client.company_id == company.id).count() == 0 and (
            db.query(Project).filter(Project.company_id == company.id).count() == 0
        ):
            db.delete(company)
            removed["companies"] = 1

    db.commit()
    return removed


def count_demo_rows(db: Session) -> dict[str, int]:
    """Read-only: how many demo rows currently exist, per table."""
    prefix = f"{DEMO_PREFIX}%"
    company_ids = [
        company.id for company in db.query(Company).filter(Company.name == DEMO_COMPANY_NAME)
    ]
    department_ids = [
        department.id
        for department in db.query(Department).filter(Department.company_id.in_(company_ids))
    ] if company_ids else []

    return {
        "companies": len(company_ids),
        "departments": len(department_ids),
        "employees": db.query(Employee).filter(Employee.employee_id.like(prefix)).count(),
        "clients": db.query(Client).filter(Client.client_id.like(prefix)).count(),
        "projects": db.query(Project).filter(Project.project_id.like(prefix)).count(),
        "campaigns": db.query(Campaign).filter(Campaign.campaign_id.like(prefix)).count(),
        "business_kpis": (
            db.query(BusinessKPI).filter(BusinessKPI.department_id.in_(department_ids)).count()
            if department_ids
            else 0
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Opt-in synthetic demo data.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--apply", action="store_true", help="insert missing demo rows")
    group.add_argument("--remove", action="store_true", help="delete only demo rows")
    args = parser.parse_args()

    from backend.app.database.session import SessionLocal

    db = SessionLocal()
    try:
        if args.remove:
            result = remove_demo_data(db)
            print("Removed demo rows:", result)
        else:
            result = seed_demo_data(db, apply=args.apply)
            verb = "Added" if args.apply else "Would add (dry run, nothing written)"
            print(f"{verb}:", result)
            if not args.apply:
                print("Re-run with --apply to write these rows.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
