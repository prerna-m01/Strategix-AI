from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.auth.dependencies import get_current_user
from backend.app.core.logger import logger
from backend.app.database.session import get_db
from backend.app.ml.config import (
    EXCLUDED_COLUMNS,
    FEATURE_COLUMNS,
    TARGET_COLUMN,
    TRAINING_STATUSES,
)
from backend.app.ml.pipeline import (
    MODEL_TYPE,
    RevenueModelResult,
    run_campaign_revenue_model,
)
from backend.app.models.campaign import Campaign
from backend.app.models.user import User
from backend.app.schemas.ml import (
    CampaignRevenueModelStatusResponse,
    RevenueEstimateRequest,
    RevenueEstimateResponse,
)

router = APIRouter(
    prefix="/ml",
    tags=["Machine Learning"],
)

# The last trained result, reused until the training data changes.
_cache: dict = {"key": None, "result": None}


def _training_data_key(db: Session) -> tuple:
    """Cheap fingerprint of the finished campaigns the model learns from."""
    count, budget, revenue, last_id = (
        db.query(
            func.count(Campaign.id),
            func.coalesce(func.sum(Campaign.budget), 0),
            func.coalesce(func.sum(Campaign.revenue_generated), 0),
            func.coalesce(func.max(Campaign.id), 0),
        )
        .filter(Campaign.status.in_(TRAINING_STATUSES))
        .one()
    )
    return (count, float(budget), float(revenue), last_id)


def _current_result(db: Session) -> RevenueModelResult:
    key = _training_data_key(db)
    if _cache["key"] != key or _cache["result"] is None:
        _cache["result"] = run_campaign_revenue_model(db)
        _cache["key"] = key
    return _cache["result"]


def _unavailable_reason(result: RevenueModelResult) -> str:
    if result.model is not None:
        return ""
    if result.status == "insufficient_data":
        return "Not enough finished campaigns to train a model yet."
    return "The model did not beat always guessing the average, so estimates are switched off."


@router.get(
    "/campaign-revenue/status",
    response_model=CampaignRevenueModelStatusResponse,
)
def get_campaign_revenue_model_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Trains (or reuses) the campaign revenue model on finished
    campaigns and reports its held-out accuracy next to the mean
    baseline's, or `insufficient_data` with the actual row count."""
    try:
        result = _current_result(db)
    except Exception:  # noqa: BLE001
        logger.exception("Campaign revenue pipeline failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The revenue model is currently unavailable.",
        )

    model = result.model
    return {
        "use_case": "Campaign revenue prediction",
        "problem_type": "Supervised regression",
        "target": TARGET_COLUMN,
        "features": FEATURE_COLUMNS,
        "excluded_columns": EXCLUDED_COLUMNS,
        "model_type": MODEL_TYPE,
        "status": result.status,
        "row_count": result.row_count,
        "minimum_required": result.minimum_required,
        "recommended_for_production": result.recommended_for_production,
        "message": result.message,
        "metrics": asdict(result.metrics) if result.metrics else None,
        "baseline_metrics": asdict(result.baseline_metrics) if result.baseline_metrics else None,
        "beats_baseline": result.beats_baseline,
        "drivers": model.drivers if model else [],
        "feature_options": model.options if model else {},
        "prediction_available": model is not None,
        "prediction_unavailable_reason": _unavailable_reason(result),
    }


@router.post(
    "/campaign-revenue/estimate",
    response_model=RevenueEstimateResponse,
)
def estimate_campaign_revenue(
    request: RevenueEstimateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Estimated revenue for one campaign, with a likely range. Only
    answers when the model beats the mean baseline; channel, project
    type and industry must be values the model was trained on."""
    try:
        result = _current_result(db)
    except Exception:  # noqa: BLE001
        logger.exception("Campaign revenue pipeline failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The revenue model is currently unavailable.",
        )

    model = result.model
    if model is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=_unavailable_reason(result),
        )

    features = request.model_dump()
    for column, allowed in model.options.items():
        if features[column] not in allowed:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Unknown {column.replace('_', ' ')}: {features[column]!r}.",
            )

    return model.predict(features)
