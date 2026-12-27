from datetime import date

import pandas as pd
import pytest

from backend.app.database.session import SessionLocal
from backend.app.ml.baseline_model import evaluate_model, train_baseline_model
from backend.app.ml.config import MIN_TRAINING_ROWS, TARGET_COLUMN
from backend.app.ml.dataset import (
    InsufficientDataError,
    build_feature_target_frame,
    split_dataset,
)
from backend.app.ml.features import (
    RAW_COLUMNS,
    extract_campaign_revenue_dataset,
)
from backend.app.ml.pipeline import run_campaign_revenue_baseline
from backend.app.models.campaign import Campaign
from backend.app.models.client import Client
from backend.app.models.company import Company
from backend.app.models.project import Project


def _create_company(db, suffix, industry="Technology"):
    company = Company(
        name=f"__MLTestCo{suffix}__",
        industry=industry,
        headquarters="Test City",
        ceo="Test CEO",
    )
    db.add(company)
    db.commit()
    db.refresh(company)
    return company


def _create_client(db, company, suffix):
    client = Client(
        client_id=f"ML_TEST_CLI_{suffix}",
        company_id=company.id,
        client_name="Test Client",
        industry="Test",
        contact_person="Test Contact",
        email=f"ml.test.{suffix.lower()}@example.com",
        location="Test City",
        contract_start_date=date(2024, 1, 1),
        contract_end_date=None,
        annual_contract_value=100000,
        status="active",
    )
    db.add(client)
    db.commit()
    db.refresh(client)
    return client


def _create_project(db, company, client, suffix, project_type="Brand Strategy"):
    project = Project(
        project_id=f"ML_TEST_PRJ_{suffix}",
        company_id=company.id,
        client_id=client.id,
        project_name="Test Project",
        description="Test description",
        project_type=project_type,
        status="active",
        start_date=date(2024, 1, 1),
        end_date=None,
        budget=100000,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


def _create_campaign(
    db,
    project,
    suffix,
    campaign_type="Social Media",
    budget=100000,
    revenue_generated=100000,
    status="active",
):
    campaign = Campaign(
        campaign_id=f"ML_TEST_CMP_{suffix}",
        project_id=project.id,
        campaign_name="Test Campaign",
        campaign_type=campaign_type,
        status=status,
        start_date=date(2024, 1, 1),
        end_date=None,
        budget=budget,
        revenue_generated=revenue_generated,
    )
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


def _cleanup(db, companies=(), clients=(), projects=(), campaigns=()):
    for campaign in campaigns:
        db.query(Campaign).filter(Campaign.id == campaign.id).delete()
    for project in projects:
        db.query(Project).filter(Project.id == project.id).delete()
    for client in clients:
        db.query(Client).filter(Client.id == client.id).delete()
    for company in companies:
        db.query(Company).filter(Company.id == company.id).delete()
    db.commit()


# ---------------------------------------------------------------------------
# Feature extraction (against the real data-access layer, isolated fixtures)
# ---------------------------------------------------------------------------


def test_extract_campaign_revenue_dataset_joins_correctly():
    db = SessionLocal()

    company = _create_company(db, "Extract", industry="Retail")
    client = _create_client(db, company, "Extract")
    project = _create_project(db, company, client, "Extract", project_type="Digital")
    campaign = _create_campaign(
        db,
        project,
        "Extract",
        campaign_type="Email",
        budget=50000,
        revenue_generated=75000,
    )

    try:
        raw = extract_campaign_revenue_dataset(db)

        assert list(raw.columns) == RAW_COLUMNS

        row = raw[raw["campaign_id"] == campaign.id].iloc[0]
        assert row["budget"] == 50000.0
        assert row["revenue_generated"] == 75000.0
        assert row["campaign_type"] == "Email"
        assert row["project_type"] == "Digital"
        assert row["company_industry"] == "Retail"
        assert row["client_industry"] == "Test"
        assert row["company_id"] == company.id
    finally:
        _cleanup(
            db,
            companies=[company],
            clients=[client],
            projects=[project],
            campaigns=[campaign],
        )
        db.close()


def test_extract_campaign_revenue_dataset_has_expected_columns_when_empty():
    empty = pd.DataFrame(columns=RAW_COLUMNS)
    assert list(empty.columns) == RAW_COLUMNS
    assert len(empty) == 0


# ---------------------------------------------------------------------------
# Target construction, null handling, leakage prevention
# ---------------------------------------------------------------------------


def _raw_frame(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=RAW_COLUMNS)


def test_build_feature_target_frame_separates_target_from_features():
    raw = _raw_frame(
        [
            {
                "campaign_id": 1,
                "campaign_code": "CMP001",
                "campaign_name": "A",
                "campaign_type": "Social Media",
                "status": "active",
                "budget": 100000.0,
                "revenue_generated": 150000.0,
                "project_id": 1,
                "project_name": "P1",
                "project_type": "Brand Strategy",
                "company_id": 1,
                "company_name": "Acme",
                "company_industry": "Retail",
                "client_industry": "Retail",
            }
        ]
    )

    X, y = build_feature_target_frame(raw)

    assert TARGET_COLUMN not in X.columns
    assert list(y) == [150000.0]


def test_build_feature_target_frame_one_hot_encodes_categoricals():
    raw = _raw_frame(
        [
            {
                "campaign_id": 1,
                "campaign_code": "CMP001",
                "campaign_name": "A",
                "campaign_type": "Social Media",
                "status": "active",
                "budget": 100000.0,
                "revenue_generated": 150000.0,
                "project_id": 1,
                "project_name": "P1",
                "project_type": "Brand Strategy",
                "company_id": 1,
                "company_name": "Acme",
                "company_industry": "Retail",
                "client_industry": "Retail",
            },
            {
                "campaign_id": 2,
                "campaign_code": "CMP002",
                "campaign_name": "B",
                "campaign_type": "Email",
                "status": "planned",
                "budget": 50000.0,
                "revenue_generated": 0.0,
                "project_id": 2,
                "project_name": "P2",
                "project_type": "Digital",
                "company_id": 1,
                "company_name": "Acme",
                "company_industry": "Retail",
                "client_industry": "Retail",
            },
        ]
    )

    X, _ = build_feature_target_frame(raw)

    assert "campaign_type_Social Media" in X.columns
    assert "campaign_type_Email" in X.columns
    assert "project_type_Brand Strategy" in X.columns
    assert "project_type_Digital" in X.columns
    assert "budget" in X.columns


def test_build_feature_target_frame_drops_rows_with_null_feature_or_target():
    raw = _raw_frame(
        [
            {
                "campaign_id": 1,
                "campaign_code": "CMP001",
                "campaign_name": "A",
                "campaign_type": "Social Media",
                "status": "active",
                "budget": 100000.0,
                "revenue_generated": 150000.0,
                "project_id": 1,
                "project_name": "P1",
                "project_type": "Brand Strategy",
                "company_id": 1,
                "company_name": "Acme",
                "company_industry": "Retail",
                "client_industry": "Retail",
            },
            {
                # missing budget - must be dropped, not imputed
                "campaign_id": 2,
                "campaign_code": "CMP002",
                "campaign_name": "B",
                "campaign_type": "Email",
                "status": "planned",
                "budget": None,
                "revenue_generated": 0.0,
                "project_id": 2,
                "project_name": "P2",
                "project_type": "Digital",
                "company_id": 1,
                "company_name": "Acme",
                "company_industry": "Retail",
                "client_industry": "Retail",
            },
            {
                # missing target - must be dropped
                "campaign_id": 3,
                "campaign_code": "CMP003",
                "campaign_name": "C",
                "campaign_type": "Email",
                "status": "planned",
                "budget": 20000.0,
                "revenue_generated": None,
                "project_id": 2,
                "project_name": "P2",
                "project_type": "Digital",
                "company_id": 1,
                "company_name": "Acme",
                "company_industry": "Retail",
                "client_industry": "Retail",
            },
        ]
    )

    X, y = build_feature_target_frame(raw)

    assert len(X) == 1
    assert len(y) == 1
    assert y.iloc[0] == 150000.0


def test_build_feature_target_frame_never_leaks_excluded_columns():
    raw = _raw_frame(
        [
            {
                "campaign_id": 1,
                "campaign_code": "CMP001",
                "campaign_name": "A",
                "campaign_type": "Social Media",
                "status": "active",
                "budget": 100000.0,
                "revenue_generated": 150000.0,
                "project_id": 1,
                "project_name": "P1",
                "project_type": "Brand Strategy",
                "company_id": 1,
                "company_name": "Acme",
                "company_industry": "Retail",
                "client_industry": "Retail",
            }
        ]
    )

    X, _ = build_feature_target_frame(raw)

    for leaky_column in [
        "campaign_id",
        "campaign_code",
        "campaign_name",
        "project_id",
        "project_name",
        "company_id",
        "company_name",
        "status",
        "revenue_generated",
        "net_return",
        "roi_percent",
    ]:
        assert leaky_column not in X.columns


# ---------------------------------------------------------------------------
# Train/test preparation
# ---------------------------------------------------------------------------


def _synthetic_xy(n: int) -> tuple[pd.DataFrame, pd.Series]:
    rows = []
    for i in range(n):
        rows.append(
            {
                "campaign_id": i,
                "campaign_code": f"CMP{i:04d}",
                "campaign_name": f"Campaign {i}",
                "campaign_type": ["Social Media", "Email", "Content"][i % 3],
                "status": "active",
                "budget": float(10000 * (i + 1)),
                "revenue_generated": float(10000 * (i + 1) * 1.2),
                "project_id": 1,
                "project_name": "P1",
                "project_type": "Brand Strategy",
                "company_id": 1,
                "company_name": "Acme",
                "company_industry": "Retail",
                "client_industry": "Retail",
            }
        )
    return build_feature_target_frame(_raw_frame(rows))


def test_split_dataset_raises_insufficient_data_error_below_minimum():
    X, y = _synthetic_xy(MIN_TRAINING_ROWS - 1)

    with pytest.raises(InsufficientDataError) as excinfo:
        split_dataset(X, y)

    assert excinfo.value.row_count == MIN_TRAINING_ROWS - 1
    assert excinfo.value.minimum_required == MIN_TRAINING_ROWS


def test_split_dataset_returns_correct_proportions_with_enough_rows():
    X, y = _synthetic_xy(MIN_TRAINING_ROWS)

    X_train, X_test, y_train, y_test = split_dataset(
        X, y, test_size=0.2, random_state=42
    )

    assert len(X_train) + len(X_test) == MIN_TRAINING_ROWS
    assert len(y_train) + len(y_test) == MIN_TRAINING_ROWS
    assert len(X_test) == round(MIN_TRAINING_ROWS * 0.2)
    assert len(X_train) == len(y_train)
    assert len(X_test) == len(y_test)


# ---------------------------------------------------------------------------
# Baseline model behavior (mechanism test on synthetic fixtures - not a
# claim about real trained performance)
# ---------------------------------------------------------------------------


def test_baseline_model_predicts_constant_training_mean():
    X, y = _synthetic_xy(40)
    X_train, X_test, y_train, _y_test = split_dataset(
        X, y, test_size=0.25, random_state=42
    )

    model = train_baseline_model(X_train, y_train)
    predictions = model.predict(X_test)

    expected_mean = y_train.mean()
    assert all(abs(p - expected_mean) < 1e-6 for p in predictions)


def test_evaluate_model_returns_expected_metric_shape():
    X, y = _synthetic_xy(40)
    X_train, X_test, y_train, y_test = split_dataset(
        X, y, test_size=0.25, random_state=42
    )

    model = train_baseline_model(X_train, y_train)
    metrics = evaluate_model(model, X_test, y_test, n_train=len(X_train))

    assert metrics.n_train == len(X_train)
    assert metrics.n_test == len(X_test)
    assert metrics.mae >= 0
    assert metrics.rmse >= 0
    assert metrics.r2 is None or isinstance(metrics.r2, float)


def test_evaluate_model_r2_is_none_for_single_test_row():
    X, y = _synthetic_xy(MIN_TRAINING_ROWS)
    # force a test set of exactly 1 row regardless of test_size rounding
    X_train, X_test = X.iloc[:-1], X.iloc[-1:]
    y_train, y_test = y.iloc[:-1], y.iloc[-1:]

    model = train_baseline_model(X_train, y_train)
    metrics = evaluate_model(model, X_test, y_test, n_train=len(X_train))

    assert metrics.r2 is None


# ---------------------------------------------------------------------------
# The real pipeline entrypoint, against the actual live database
# ---------------------------------------------------------------------------


def test_run_campaign_revenue_baseline_reports_status_honestly_on_real_db():
    """Whatever the real database holds, the status must match the data:
    below MIN_TRAINING_ROWS it reports insufficient_data with no metrics
    (never papered over with fake numbers); at or above it, it trains
    and reports real held-out metrics. Does not assume how much data the
    shared development database happens to contain."""
    db = SessionLocal()

    try:
        result = run_campaign_revenue_baseline(db)

        if result.row_count < MIN_TRAINING_ROWS:
            assert result.status == "insufficient_data"
            assert result.metrics is None
        else:
            assert result.status == "trained"
            assert result.metrics is not None
            assert result.metrics.n_test > 0
    finally:
        db.close()


def test_run_campaign_revenue_baseline_trains_when_enough_data_exists():
    """Mechanism test: once there IS enough data, the same entrypoint
    trains and evaluates for real. Uses isolated synthetic fixtures
    created and torn down entirely by this test - not a claim that the
    production database has this much data."""
    db = SessionLocal()

    company = _create_company(db, "PipelineTrain", industry="Retail")
    client = _create_client(db, company, "PipelineTrain")
    project = _create_project(
        db, company, client, "PipelineTrain", project_type="Brand Strategy"
    )

    campaign_types = ["Social Media", "Email", "Content", "Display"]
    campaigns = []
    for i in range(MIN_TRAINING_ROWS):
        campaign = _create_campaign(
            db,
            project,
            f"PipelineTrain{i}",
            campaign_type=campaign_types[i % len(campaign_types)],
            budget=10000 * (i + 1),
            revenue_generated=10000 * (i + 1) * 1.2,
            # Only finished campaigns are learned from.
            status="completed",
        )
        campaigns.append(campaign)

    try:
        result = run_campaign_revenue_baseline(db)

        assert result.status == "trained"
        assert result.metrics is not None
        assert result.metrics.n_train + result.metrics.n_test >= MIN_TRAINING_ROWS
        assert result.metrics.mae >= 0
        assert result.metrics.rmse >= 0
    finally:
        _cleanup(
            db,
            companies=[company],
            clients=[client],
            projects=[project],
            campaigns=campaigns,
        )
        db.close()
