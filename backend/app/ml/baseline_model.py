from dataclasses import dataclass

import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


@dataclass
class EvaluationMetrics:
    mae: float
    rmse: float
    r2: float | None
    n_train: int
    n_test: int


def train_baseline_model(
    X_train: pd.DataFrame,
    y_train: pd.Series,
) -> DummyRegressor:
    """The smallest defensible baseline for a regression target:
    always predicts the training-set mean revenue, ignoring every
    feature. Any feature-based model must beat this on held-out data
    to be worth using at all."""
    model = DummyRegressor(strategy="mean")
    model.fit(X_train, y_train)
    return model


def evaluate_model(
    model: DummyRegressor,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    n_train: int,
) -> EvaluationMetrics:
    predictions = model.predict(X_test)

    # R^2 is undefined (and misleading) with fewer than 2 test points.
    r2 = float(r2_score(y_test, predictions)) if len(y_test) >= 2 else None

    return EvaluationMetrics(
        mae=float(mean_absolute_error(y_test, predictions)),
        rmse=float(mean_squared_error(y_test, predictions) ** 0.5),
        r2=r2,
        n_train=n_train,
        n_test=len(y_test),
    )
