from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, field_validator

from backend.app.core.currency import DEFAULT_CURRENCY, CurrencyCode
from backend.app.schemas.fields import Amount, Category, Code, Name, Status, not_before


class CampaignCreate(BaseModel):
    campaign_id: Code
    project_id: int
    campaign_name: Name
    campaign_type: Category
    status: Status
    start_date: date
    end_date: date | None = None
    budget: Amount
    revenue_generated: Amount
    currency: CurrencyCode = DEFAULT_CURRENCY

    _check_end = field_validator("end_date")(not_before("start_date"))


class CampaignResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    campaign_id: str
    project_id: int
    campaign_name: str
    campaign_type: str
    status: str
    start_date: date
    end_date: date | None
    budget: Decimal
    revenue_generated: Decimal
    currency: str
