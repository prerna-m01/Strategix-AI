from datetime import date

from backend.app.etl.demo_seed import (
    CAMPAIGN_COUNT,
    DEMO_COMPANY_NAME,
    DEMO_PREFIX,
    build_demo_plan,
    count_demo_rows,
    remove_demo_data,
    seed_demo_data,
)
from backend.app.ml.config import MIN_TRAINING_ROWS
from backend.app.ml.pipeline import run_campaign_revenue_baseline
from backend.app.models.company import Company
from backend.app.models.department import Department
from backend.app.models.employee import Employee


def _add_real_rows(db):
    company = Company(name="Real Co", industry="x", headquarters="y", ceo="z")
    db.add(company)
    db.flush()
    department = Department(name="Real Dept", company_id=company.id)
    db.add(department)
    db.flush()
    db.add(
        Employee(
            employee_id="REAL-1",
            full_name="Real Person",
            email="real@example.com",
            department_id=department.id,
            job_title="t",
            location="l",
            employment_type="Full-Time",
            hire_date=date(2020, 1, 1),
            annual_salary=1,
        )
    )
    db.commit()


def test_plan_is_deterministic_and_clearly_labelled():
    first = build_demo_plan()
    second = build_demo_plan()

    assert first == second
    for key in ("employees", "clients", "projects", "campaigns"):
        code_field = {"employees": "employee_id", "clients": "client_id",
                      "projects": "project_id", "campaigns": "campaign_id"}[key]
        assert all(row[code_field].startswith(DEMO_PREFIX) for row in first[key])


def test_demo_data_stays_below_ml_training_minimum():
    assert CAMPAIGN_COUNT < MIN_TRAINING_ROWS


def test_dry_run_writes_nothing(sqlite_db):
    would_add = seed_demo_data(sqlite_db, apply=False)

    assert would_add["campaigns"] == CAMPAIGN_COUNT
    assert sqlite_db.query(Company).count() == 0
    assert count_demo_rows(sqlite_db)["campaigns"] == 0


def test_apply_is_idempotent_and_leaves_real_rows_alone(sqlite_db):
    _add_real_rows(sqlite_db)

    first = seed_demo_data(sqlite_db, apply=True)
    second = seed_demo_data(sqlite_db, apply=True)

    assert first["companies"] == 1
    assert first["campaigns"] == CAMPAIGN_COUNT
    assert all(count == 0 for count in second.values())
    assert count_demo_rows(sqlite_db)["campaigns"] == CAMPAIGN_COUNT
    assert sqlite_db.query(Employee).filter(Employee.employee_id == "REAL-1").count() == 1


def test_demo_data_does_not_make_the_ml_model_look_trained(sqlite_db):
    seed_demo_data(sqlite_db, apply=True)

    result = run_campaign_revenue_baseline(sqlite_db)

    assert result.status == "insufficient_data"
    assert result.metrics is None


def test_remove_deletes_only_demo_rows(sqlite_db):
    _add_real_rows(sqlite_db)
    seed_demo_data(sqlite_db, apply=True)

    remove_demo_data(sqlite_db)

    assert all(count == 0 for count in count_demo_rows(sqlite_db).values())
    assert sqlite_db.query(Company).filter(Company.name == DEMO_COMPANY_NAME).count() == 0
    assert sqlite_db.query(Company).filter(Company.name == "Real Co").count() == 1
    assert sqlite_db.query(Employee).count() == 1
