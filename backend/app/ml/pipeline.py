from dataclasses import dataclass

from sqlalchemy.orm import Session

from backend.app.ml.baseline_model import (
    EvaluationMetrics,
    evaluate_model,
    train_baseline_model,
)
from backend.app.ml.config import MIN_TRAINING_ROWS, RECOMMENDED_PRODUCTION_ROWS
from backend.app.ml.dataset import (
    InsufficientDataError,
    build_feature_target_frame,
    split_dataset,
)
from backend.app.ml.features import extract_campaign_revenue_dataset


@dataclass
class BaselineResult:
    status: str  # "insufficient_data" or "trained"
    row_count: int
    minimum_required: int
    recommended_for_production: int
    message: str
    metrics: EvaluationMetrics | None = None


def run_campaign_revenue_baseline(db: Session) -> BaselineResult:
    """The real entrypoint: pulls the current campaign data, and only
    trains/evaluates a baseline if there's enough of it. Never
    fabricates metrics from an undersized dataset — if there isn't
    enough data, it says so and stops."""
    raw = extract_campaign_revenue_dataset(db)
    X, y = build_feature_target_frame(raw)

    try:
        X_train, X_test, y_train, y_test = split_dataset(X, y)
    except InsufficientDataError as error:
        return BaselineResult(
            status="insufficient_data",
            row_count=error.row_count,
            minimum_required=error.minimum_required,
            recommended_for_production=RECOMMENDED_PRODUCTION_ROWS,
            message=(
                f"Only {error.row_count} usable campaign row(s) after "
                f"cleaning; at least {MIN_TRAINING_ROWS} are required "
                "to attempt a train/test split, and "
                f"{RECOMMENDED_PRODUCTION_ROWS}+ across varied "
                "campaign/project types would be needed for a "
                "production-credible baseline. No model was trained."
            ),
        )

    model = train_baseline_model(X_train, y_train)
    metrics = evaluate_model(model, X_test, y_test, n_train=len(X_train))

    return BaselineResult(
        status="trained",
        row_count=len(X),
        minimum_required=MIN_TRAINING_ROWS,
        recommended_for_production=RECOMMENDED_PRODUCTION_ROWS,
        message="Baseline DummyRegressor trained and evaluated.",
        metrics=metrics,
    )
