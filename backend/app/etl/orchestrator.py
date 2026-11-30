from pathlib import Path

from sqlalchemy.orm import Session

from backend.app.etl.config import (
    BUSINESS_KPI_RAW_FILE,
    CAMPAIGN_RAW_FILE,
    CLIENT_RAW_FILE,
    COMPANY_RAW_FILE,
    DEPARTMENT_RAW_FILE,
    EMPLOYEE_RAW_FILE,
    PROJECT_RAW_FILE,
)
from backend.app.etl.loaders import (
    load_business_kpis,
    load_campaigns,
    load_clients,
    load_companies,
    load_departments,
    load_employees,
    load_projects,
)
from backend.app.etl.pipeline import (
    process_business_kpi_csv,
    process_campaign_csv,
    process_client_csv,
    process_company_csv,
    process_department_csv,
    process_employee_csv,
    process_project_csv,
)

# Dependency order: each step's FK/name resolution depends on the
# entities loaded by the steps before it.
ETL_STEPS = [
    ("companies", COMPANY_RAW_FILE, process_company_csv, load_companies),
    (
        "departments",
        DEPARTMENT_RAW_FILE,
        process_department_csv,
        load_departments,
    ),
    # employees.csv has no company column; load_employees is given the
    # company explicitly (see _employee_company_name below).
    ("employees", EMPLOYEE_RAW_FILE, process_employee_csv, load_employees),
    ("clients", CLIENT_RAW_FILE, process_client_csv, load_clients),
    ("projects", PROJECT_RAW_FILE, process_project_csv, load_projects),
    ("campaigns", CAMPAIGN_RAW_FILE, process_campaign_csv, load_campaigns),
    (
        "business_kpis",
        BUSINESS_KPI_RAW_FILE,
        process_business_kpi_csv,
        load_business_kpis,
    ),
]


class EtlStepError(ValueError):
    """A step failed. Carries which step failed and what the steps
    before it had already committed, so a partial run is reported
    accurately instead of as a bare exception."""

    def __init__(self, step: str, completed: dict[str, int], cause: Exception):
        self.step = step
        self.completed = completed
        self.cause = cause
        super().__init__(f"ETL step '{step}' failed: {cause}")


def _employee_company_name(companies_file: str | Path) -> str:
    """employees.csv identifies departments by name only, and
    department names are only unique within a company. The company is
    therefore taken from the companies file of the same run, which
    must name exactly one company -- otherwise the department lookup
    would be ambiguous and the run stops rather than guessing."""
    names = {record["name"] for record in process_company_csv(companies_file)}

    if len(names) != 1:
        raise ValueError(
            "employees.csv has no company column, so the companies file "
            f"must contain exactly one company; found {len(names)}. "
            "Pass employee_company_name explicitly."
        )

    return names.pop()


def run_etl_pipeline(
    db: Session,
    raw_files: dict[str, str | Path] | None = None,
    employee_company_name: str | None = None,
) -> dict[str, int]:
    """Run the seven entity ETL pipelines in dependency order.

    Each step is read -> validate -> transform -> load, reusing the
    existing per-entity pipeline/loader functions. A step is only run
    after every step it depends on has completed, so a downstream
    entity never loads before its required parent/reference data is
    available. If a step raises (validation failure, missing/ambiguous
    FK resolution), the run stops immediately with an EtlStepError
    naming the failed step and the per-step counts already committed;
    no later step executes. Committed steps remain committed, which is
    safe because every loader is independently idempotent.
    """

    files = dict(raw_files or {})

    results: dict[str, int] = {}

    for name, default_path, process_fn, load_fn in ETL_STEPS:
        file_path = files.get(name, default_path)

        try:
            records = process_fn(file_path)

            if name == "employees":
                company_name = employee_company_name or _employee_company_name(
                    files.get("companies", COMPANY_RAW_FILE)
                )
                results[name] = load_fn(db, records, company_name)
            else:
                results[name] = load_fn(db, records)
        except Exception as error:
            db.rollback()
            raise EtlStepError(name, dict(results), error) from error

    return results


if __name__ == "__main__":
    from backend.app.database.session import SessionLocal

    db = SessionLocal()

    try:
        results = run_etl_pipeline(db)

        for name, loaded in results.items():
            print(f"{name}: {loaded} new row(s) loaded")
    except EtlStepError as error:
        for name, loaded in error.completed.items():
            print(f"{name}: {loaded} new row(s) loaded")
        print(f"STOPPED at '{error.step}': {error.cause}")
        print("Later steps were not run. Earlier steps stay committed.")
        raise SystemExit(1)
    finally:
        db.close()
