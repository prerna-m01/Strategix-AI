from pydantic import BaseModel


class EtlReadinessResponse(BaseModel):
    ready: bool
    message: str
    source_record_counts: dict[str, int]


class FeatureStatusResponse(BaseModel):
    name: str
    available: bool
    detail: str


class SystemStatusResponse(BaseModel):
    app_name: str
    app_version: str
    environment: str
    database: str
    alembic_revision: str | None
    table_row_counts: dict[str, int]
    demo_row_counts: dict[str, int]
    duplicate_company_names: list[str]
    etl: EtlReadinessResponse
    features: list[FeatureStatusResponse]
