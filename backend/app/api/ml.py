from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.auth.dependencies import get_current_user
from backend.app.core.logger import logger
from backend.app.database.session import get_db
from backend.app.ml.config import (
    EXCLUDED_COLUMNS,
    FEATURE_COLUMNS,
    TARGET_COLUMN,
)
from backend.app.ml.pipeline import run_campaign_revenue_baseline
from backend.app.models.user import User
from backend.app.schemas.ml import CampaignRevenueModelStatusResponse

router = APIRouter(
    prefix="/ml",
    tags=["Machine Learning"],
)

# No prediction endpoint is exposed. The pipeline trains an in-memory
# DummyRegressor(strategy="mean") per call and persists nothing: its
# "prediction" for any input is the training-set mean, which would
# look like a forecast without being one.
PREDICTION_UNAVAILABLE_REASON = (
    "Per-campaign predictions are not offered. The only model the "
    "pipeline trains is a mean baseline that returns the same value "
    "for every input, so it cannot forecast an individual campaign. "
    "A feature-based model that beats this baseline on held-out data "
    "is required first."
)


@router.get(
    "/campaign-revenue/status",
    response_model=CampaignRevenueModelStatusResponse,
)
def get_campaign_revenue_model_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Runs the real campaign-revenue baseline pipeline against the
    current database and reports what it found: either evaluation
    metrics, or `insufficient_data` with the actual row count."""
    try:
        result = run_campaign_revenue_baseline(db)
    except Exception:
        logger.exception("Campaign revenue pipeline failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The revenue model pipeline is currently unavailable.",
        )

    return {
        "use_case": "Campaign revenue prediction",
        "problem_type": "Supervised regression",
        "target": TARGET_COLUMN,
        "features": FEATURE_COLUMNS,
        "excluded_columns": EXCLUDED_COLUMNS,
        "model_type": "DummyRegressor (mean baseline)",
        "status": result.status,
        "row_count": result.row_count,
        "minimum_required": result.minimum_required,
        "recommended_for_production": result.recommended_for_production,
        "message": result.message,
        "metrics": asdict(result.metrics) if result.metrics else None,
        "prediction_available": False,
        "prediction_unavailable_reason": PREDICTION_UNAVAILABLE_REASON,
    }
