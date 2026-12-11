from typing import Literal

from pydantic import BaseModel, Field


class ModelMetricsResponse(BaseModel):
    mae: float
    rmse: float
    r2: float | None
    n_train: int
    n_test: int


class DriverResponse(BaseModel):
    feature: str
    importance: float


class CampaignRevenueModelStatusResponse(BaseModel):
    use_case: str
    problem_type: str
    target: str
    features: list[str]
    excluded_columns: list[str]
    model_type: str
    status: Literal["trained", "insufficient_data"]
    row_count: int
    minimum_required: int
    recommended_for_production: int
    message: str
    metrics: ModelMetricsResponse | None
    baseline_metrics: ModelMetricsResponse | None = None
    beats_baseline: bool = False
    drivers: list[DriverResponse] = []
    # Valid values for each categorical input of the estimate form.
    feature_options: dict[str, list[str]] = {}
    prediction_available: bool
    prediction_unavailable_reason: str


class RevenueEstimateRequest(BaseModel):
    budget: float = Field(gt=0, le=100_000_000)
    campaign_type: str = Field(min_length=1, max_length=100)
    project_type: str = Field(min_length=1, max_length=100)
    client_industry: str = Field(min_length=1, max_length=100)


class RevenueEstimateResponse(BaseModel):
    estimate: float
    low: float
    high: float
    currency: Literal["USD"] = "USD"
