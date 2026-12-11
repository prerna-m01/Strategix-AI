from dataclasses import dataclass

from sqlalchemy.orm import Session

from backend.app.ml.baseline_model import (
    EvaluationMetrics,
    evaluate_model,
    train_baseline_model,
)
from backend.app.ml.config import (
    FEATURE_COLUMNS,
    MIN_TRAINING_ROWS,
    RECOMMENDED_PRODUCTION_ROWS,
    TARGET_COLUMN,
    TRAINING_STATUSES,
)
from backend.app.ml.dataset import (
    InsufficientDataError,
    build_feature_target_frame,
    split_dataset,
)
from backend.app.ml.features import extract_campaign_revenue_dataset
from backend.app.ml.revenue_model import (
    RevenueModel,
    evaluate_revenue_model,
    train_revenue_model,
)

MODEL_TYPE = "Gradient boosting (log scale), checked against a mean baseline"


@dataclass
class RevenueModelResult:
    status: str  # "insufficient_data" or "trained"
    row_count: int
    minimum_required: int
    recommended_for_production: int
    message: str
    # The gradient-boosting model's held-out metrics.
    metrics: EvaluationMetrics | None = None
    # The mean baseline's metrics on the same held-out campaigns.
    baseline_metrics: EvaluationMetrics | None = None
    beats_baseline: bool = False
    # Present only when the model beats the baseline, so callers can
    # never serve estimates from a model that is worse than an average.
    model: RevenueModel | None = None


# Older name, kept for callers that predate the feature-based model.
BaselineResult = RevenueModelResult


def run_campaign_revenue_model(db: Session) -> RevenueModelResult:
    """Pulls finished campaigns, trains the model and the mean baseline
    on the same split, and reports both. Never fabricates metrics from
    an undersized dataset: below MIN_TRAINING_ROWS it says so and stops.
    """
    raw = extract_campaign_revenue_dataset(db)
    raw = raw[raw["status"].isin(TRAINING_STATUSES)].reset_index(drop=True)
    X, y = build_feature_target_frame(raw)
    # Same row filter and numbering as build_feature_target_frame, so a
    # row label in X refers to the same campaign here.
    usable_raw = raw.dropna(subset=[*FEATURE_COLUMNS, TARGET_COLUMN]).reset_index(drop=True)

    try:
        X_train, X_test, y_train, y_test = split_dataset(X, y)
    except InsufficientDataError as error:
        return RevenueModelResult(
            status="insufficient_data",
            row_count=error.row_count,
            minimum_required=error.minimum_required,
            recommended_for_production=RECOMMENDED_PRODUCTION_ROWS,
            message=(
                f"Only {error.row_count} finished campaign(s) with usable data; "
                f"at least {MIN_TRAINING_ROWS} are needed to train and test a "
                f"model, and {RECOMMENDED_PRODUCTION_ROWS}+ across varied channels "
                "and clients for a reliable one. No model was trained."
            ),
        )

    baseline = train_baseline_model(X_train, y_train)
    baseline_metrics = evaluate_model(baseline, X_test, y_test, n_train=len(X_train))

    model = train_revenue_model(X_train, y_train, usable_raw.loc[X_train.index])
    metrics = evaluate_revenue_model(model, X_test, y_test, n_train=len(X_train))
    beats_baseline = metrics.mae < baseline_metrics.mae

    if beats_baseline:
        improvement = 1 - metrics.mae / baseline_metrics.mae if baseline_metrics.mae else 0
        message = (
            f"Trained on {len(X_train)} finished campaigns and tested on {len(X_test)} "
            f"it had not seen. Its typical error is {improvement:.0%} smaller than "
            "always guessing the average."
        )
    else:
        message = (
            "The model did not beat always guessing the average on held-out "
            "campaigns, so no estimates are offered."
        )

    return RevenueModelResult(
        status="trained",
        row_count=len(X),
        minimum_required=MIN_TRAINING_ROWS,
        recommended_for_production=RECOMMENDED_PRODUCTION_ROWS,
        message=message,
        metrics=metrics,
        baseline_metrics=baseline_metrics,
        beats_baseline=beats_baseline,
        model=model if beats_baseline else None,
    )


# Older name, kept for existing callers (agents, tests).
run_campaign_revenue_baseline = run_campaign_revenue_model
