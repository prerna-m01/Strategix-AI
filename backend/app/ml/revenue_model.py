"""Campaign revenue model: a gradient-boosted regressor that is only
trusted when it beats the mean baseline on held-out campaigns.

Revenue grows roughly in proportion to budget, with multipliers for the
channel and the client's industry, so the model learns on a log scale
(TransformedTargetRegressor with log1p / expm1). That keeps a $900k
campaign's error from swamping a $30k campaign's.
"""

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import GradientBoostingRegressor

from backend.app.ml.baseline_model import EvaluationMetrics, evaluate_model
from backend.app.ml.config import (
    CATEGORICAL_FEATURE_COLUMNS,
    FEATURE_COLUMNS,
    RANDOM_STATE,
)

# Width of the range shown around an estimate: the middle 80% of how far
# actual revenue landed from the model's estimate on held-out campaigns.
RANGE_QUANTILES = (0.10, 0.90)


@dataclass
class RevenueModel:
    estimator: TransformedTargetRegressor
    columns: list[str]
    # Valid values for each categorical feature, as seen in training.
    options: dict[str, list[str]]
    # actual / estimate at RANGE_QUANTILES on held-out campaigns.
    range_ratios: tuple[float, float] = (1.0, 1.0)
    # Share of the model's decisions driven by each input feature.
    drivers: list[dict] = field(default_factory=list)

    def predict(self, features: dict) -> dict:
        """Estimated revenue and a likely range for one campaign."""
        frame = pd.DataFrame([{column: features[column] for column in FEATURE_COLUMNS}])
        encoded = pd.get_dummies(frame, columns=CATEGORICAL_FEATURE_COLUMNS)
        encoded = encoded.reindex(columns=self.columns, fill_value=0).astype(float)
        estimate = float(max(self.estimator.predict(encoded)[0], 0.0))
        low_ratio, high_ratio = self.range_ratios
        return {
            "estimate": round(estimate, 2),
            "low": round(estimate * low_ratio, 2),
            "high": round(estimate * high_ratio, 2),
        }


def _drivers(estimator: TransformedTargetRegressor, columns: list[str]) -> list[dict]:
    """Sum the one-hot columns' importances back onto their source feature."""
    importances = estimator.regressor_.feature_importances_
    totals = {feature: 0.0 for feature in FEATURE_COLUMNS}
    for column, importance in zip(columns, importances, strict=True):
        source = next(
            (f for f in CATEGORICAL_FEATURE_COLUMNS if column.startswith(f"{f}_")), column
        )
        totals[source] = totals.get(source, 0.0) + float(importance)
    return [
        {"feature": feature, "importance": round(value, 4)}
        for feature, value in sorted(totals.items(), key=lambda item: -item[1])
    ]


def train_revenue_model(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    raw_train: pd.DataFrame,
) -> RevenueModel:
    estimator = TransformedTargetRegressor(
        regressor=GradientBoostingRegressor(
            n_estimators=300,
            max_depth=3,
            learning_rate=0.05,
            subsample=0.8,
            random_state=RANDOM_STATE,
        ),
        func=np.log1p,
        inverse_func=np.expm1,
    )
    estimator.fit(X_train, y_train)
    columns = list(X_train.columns)
    options = {
        column: sorted(str(value) for value in raw_train[column].dropna().unique())
        for column in CATEGORICAL_FEATURE_COLUMNS
    }
    return RevenueModel(
        estimator=estimator,
        columns=columns,
        options=options,
        drivers=_drivers(estimator, columns),
    )


def evaluate_revenue_model(
    model: RevenueModel,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    n_train: int,
) -> EvaluationMetrics:
    """Held-out metrics; also calibrates the model's estimate range."""
    estimates = np.maximum(model.estimator.predict(X_test), 1.0)
    ratios = np.asarray(y_test, dtype=float) / estimates
    if len(ratios) >= 5:
        low, high = np.quantile(ratios, RANGE_QUANTILES)
        model.range_ratios = (float(max(low, 0.0)), float(high))
    return evaluate_model(model.estimator, X_test, y_test, n_train=n_train)
