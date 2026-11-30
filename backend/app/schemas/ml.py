from typing import Literal

from pydantic import BaseModel


class ModelMetricsResponse(BaseModel):
    mae: float
    rmse: float
    r2: float | None
    n_train: int
    n_test: int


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
    prediction_available: bool
    prediction_unavailable_reason: str
