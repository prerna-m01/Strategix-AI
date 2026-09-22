import pandas as pd
from sklearn.model_selection import train_test_split

from backend.app.ml.config import (
    CATEGORICAL_FEATURE_COLUMNS,
    EXCLUDED_COLUMNS,
    FEATURE_COLUMNS,
    MIN_TRAINING_ROWS,
    RANDOM_STATE,
    TARGET_COLUMN,
    TEST_SIZE,
)


class InsufficientDataError(Exception):
    """Raised instead of silently training/reporting metrics on a
    dataset too small to be meaningful. Carries the actual row count
    so callers can report it rather than guessing."""

    def __init__(self, row_count: int, minimum_required: int):
        self.row_count = row_count
        self.minimum_required = minimum_required
        super().__init__(
            f"Only {row_count} usable row(s) available; at least "
            f"{minimum_required} are required to attempt a train/test "
            "split."
        )


def build_feature_target_frame(
    raw: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.Series]:
    """Turn the raw joined dataset into (X, y) ready for modeling.

    - Drops rows with a null in any feature or the target column
      (there is no sound imputation policy for a missing budget or
      revenue figure in this business domain, so such rows are
      excluded rather than guessed at).
    - One-hot encodes the categorical features.
    - Never includes an EXCLUDED_COLUMNS entry (identifiers, or
      columns mathematically derived from the target) in X.
    """
    missing_columns = [
        column
        for column in [*FEATURE_COLUMNS, TARGET_COLUMN]
        if column not in raw.columns
    ]
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    clean = raw.dropna(subset=[*FEATURE_COLUMNS, TARGET_COLUMN]).copy()

    y = clean[TARGET_COLUMN].astype(float)
    y.name = TARGET_COLUMN

    numeric_features = [
        column
        for column in FEATURE_COLUMNS
        if column not in CATEGORICAL_FEATURE_COLUMNS
    ]

    X = pd.get_dummies(
        clean[FEATURE_COLUMNS],
        columns=CATEGORICAL_FEATURE_COLUMNS,
    )

    for column in numeric_features:
        X[column] = X[column].astype(float)

    leaked_columns = set(X.columns) & set(EXCLUDED_COLUMNS)
    if leaked_columns:
        raise AssertionError(
            f"Leakage-risk column(s) ended up in the feature set: "
            f"{sorted(leaked_columns)}"
        )

    X = X.reset_index(drop=True)
    y = y.reset_index(drop=True)

    return X, y


def split_dataset(
    X: pd.DataFrame,
    y: pd.Series,
    test_size: float = TEST_SIZE,
    random_state: int = RANDOM_STATE,
):
    """Wraps sklearn's train_test_split with an explicit refusal to
    split a dataset too small to be meaningful, rather than silently
    returning a near-empty (or empty) test set."""
    if len(X) < MIN_TRAINING_ROWS:
        raise InsufficientDataError(
            row_count=len(X),
            minimum_required=MIN_TRAINING_ROWS,
        )

    return train_test_split(
        X, y, test_size=test_size, random_state=random_state
    )
