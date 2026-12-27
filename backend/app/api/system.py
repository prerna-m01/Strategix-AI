from fastapi import APIRouter, Depends
from sqlalchemy import func, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.auth.dependencies import get_current_user
from backend.app.config.settings import settings
from backend.app.core.logger import logger
from backend.app.database.session import get_db
from backend.app.etl.demo_seed import count_demo_rows
from backend.app.etl.orchestrator import ETL_STEPS
from backend.app.ml.pipeline import run_campaign_revenue_baseline
from backend.app.models import (
    BusinessKPI,
    Campaign,
    Client,
    Company,
    Department,
    Employee,
    Project,
    User,
)
from backend.app.rag.pipeline import build_knowledge_base
from backend.app.schemas.system import SystemStatusResponse

router = APIRouter(
    prefix="/system",
    tags=["System"],
)

TABLES = {
    "companies": Company,
    "departments": Department,
    "employees": Employee,
    "clients": Client,
    "projects": Project,
    "campaigns": Campaign,
    "business_kpis": BusinessKPI,
}


def _etl_readiness(db: Session, duplicate_names: set[str]) -> dict:
    """Read-only: validates the raw CSVs and checks whether loading
    them would hit an ambiguous company reference. Writes nothing."""
    counts: dict[str, int] = {}
    source_companies: set[str] = set()
    first_blocker: str | None = None

    # Every file is validated even after a blocker is found, so the
    # report shows the full source picture; the first blocker is the
    # step where a real load would stop.
    try:
        for name, path, process_fn, _ in ETL_STEPS:
            records = process_fn(path)
            counts[name] = len(records)

            if name == "companies":
                # Existing companies are skipped, not resolved, so this
                # step itself never hits the ambiguity.
                source_companies = {record["name"] for record in records}
                continue

            if name == "employees":
                # Employees resolve departments within the run's company.
                referenced = source_companies
            else:
                referenced = {
                    record["company_name"]
                    for record in records
                    if "company_name" in record
                }

            blocked = sorted(referenced & duplicate_names)
            if blocked and first_blocker is None:
                first_blocker = (
                    f"Loading {name} would stop: the database has more than "
                    f"one company named {', '.join(repr(n) for n in blocked)}, "
                    "so references to it are ambiguous. Existing rows are "
                    "never merged or deleted automatically."
                )
    except Exception as error:  # noqa: BLE001
        return {
            "ready": False,
            "message": f"Source data failed validation: {error}",
            "source_record_counts": counts,
        }

    if first_blocker:
        return {
            "ready": False,
            "message": first_blocker,
            "source_record_counts": counts,
        }

    return {
        "ready": True,
        "message": "All source files validate and no ambiguous references were found.",
        "source_record_counts": counts,
    }


@router.get(
    "/status",
    response_model=SystemStatusResponse,
)
def get_system_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Read-only overview of data and feature availability."""
    try:
        db.execute(text("SELECT 1"))
        database = "connected"
    except SQLAlchemyError:
        database = "unavailable"

    if database != "connected":
        return {
            "app_name": settings.APP_NAME,
            "app_version": settings.APP_VERSION,
            "environment": settings.ENVIRONMENT,
            "database": database,
            "alembic_revision": None,
            "table_row_counts": {},
            "demo_row_counts": {},
            "duplicate_company_names": [],
            "etl": {"ready": False, "message": "Database unavailable.", "source_record_counts": {}},
            "features": [],
        }

    try:
        alembic_revision = db.execute(
            text("SELECT version_num FROM alembic_version")
        ).scalar()
    except SQLAlchemyError:
        db.rollback()
        alembic_revision = None

    row_counts = {name: db.query(model).count() for name, model in TABLES.items()}

    duplicate_names = {
        name
        for (name,) in db.query(Company.name)
        .group_by(Company.name)
        .having(func.count(Company.id) > 1)
    }

    features = [
        {
            "name": "Business analytics",
            "available": True,
            "detail": "Aggregations over the current database contents.",
        }
    ]

    try:
        knowledge_base = build_knowledge_base()
        documents = len({chunk.doc_id for chunk in knowledge_base.chunks})
        features.append(
            {
                "name": "Knowledge assistant",
                "available": documents > 0,
                "detail": (
                    f"{documents} document(s), {len(knowledge_base.chunks)} chunk(s) indexed. "
                    "Answers are extractive quotes with citations (TF-IDF retrieval, no LLM)."
                ),
            }
        )
    except Exception:  # noqa: BLE001
        logger.exception("Knowledge base build failed during status check")
        features.append(
            {"name": "Knowledge assistant", "available": False, "detail": "Knowledge base failed to build."}
        )

    try:
        baseline = run_campaign_revenue_baseline(db)
        features.append(
            {
                "name": "Revenue prediction model",
                "available": baseline.status == "trained",
                "detail": (
                    f"{baseline.row_count} usable campaign row(s); "
                    f"{baseline.minimum_required} required to train."
                ),
            }
        )
    except Exception:  # noqa: BLE001
        logger.exception("ML pipeline failed during status check")
        features.append(
            {"name": "Revenue prediction model", "available": False, "detail": "ML pipeline failed."}
        )

    features.append(
        {
            "name": "Decision assistant",
            "available": True,
            "detail": "Read-only multi-agent workflow over analytics, ML status and knowledge retrieval.",
        }
    )
    llm_enabled = bool(settings.ANTHROPIC_API_KEY)
    features.append(
        {
            "name": "LLM provider",
            "available": llm_enabled,
            "detail": (
                f"Claude ({settings.LLM_MODEL}) writes answers and recommendations."
                if llm_enabled
                else "No ANTHROPIC_API_KEY set. AI features quote passages and use "
                "templates instead of written answers."
            ),
        }
    )

    return {
        "app_name": settings.APP_NAME,
        "app_version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "database": database,
        "alembic_revision": alembic_revision,
        "table_row_counts": row_counts,
        "demo_row_counts": count_demo_rows(db),
        "duplicate_company_names": sorted(duplicate_names),
        "etl": _etl_readiness(db, duplicate_names),
        "features": features,
    }
