from pathlib import Path

from sqlalchemy.orm import Session

from backend.app.etl.config import (
    BUSINESS_KPI_RAW_FILE,
    CAMPAIGN_RAW_FILE,
    CLIENT_RAW_FILE,
    COMPANY_RAW_FILE,
    DEPARTMENT_RAW_FILE,
    PROJECT_RAW_FILE,
)
from backend.app.etl.loaders import (
    load_business_kpis,
    load_campaigns,
    load_clients,
    load_companies,
    load_departments,
    load_projects,
)
from backend.app.etl.pipeline import (
    process_business_kpi_csv,
    process_campaign_csv,
    process_client_csv,
    process_company_csv,
    process_department_csv,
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


def run_etl_pipeline(
    db: Session,
    raw_files: dict[str, str | Path] | None = None,
) -> dict[str, int]:
    """Run the six entity ETL pipelines in dependency order.

    Each step is read -> validate -> transform -> load, reusing the
    existing per-entity pipeline/loader functions. A step is only run
    after every step it depends on has completed, so a downstream
    entity never loads before its required parent/reference data is
    available. If a step raises (validation failure, missing/ambiguous
    FK resolution), the run stops immediately and no later step
    executes; steps that already committed remain committed, which is
    safe because every loader is independently idempotent.
    """

    files = dict(raw_files or {})

    results: dict[str, int] = {}

    for name, default_path, process_fn, load_fn in ETL_STEPS:
        file_path = files.get(name, default_path)

        records = process_fn(file_path)

        results[name] = load_fn(db, records)

    return results


if __name__ == "__main__":
    from backend.app.database.session import SessionLocal

    db = SessionLocal()

    try:
        results = run_etl_pipeline(db)

        for name, loaded in results.items():
            print(f"{name}: {loaded} loaded")
    finally:
        db.close()
