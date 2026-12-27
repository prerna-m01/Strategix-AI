from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.app.core.currency import DEFAULT_CURRENCY, CurrencyCode
from backend.app.schemas.fields import Amount, Category, Code, Name, Status, not_before


class ProjectCreate(BaseModel):
    project_id: Code
    company_id: int
    client_id: int
    project_name: Name
    description: str | None = Field(default=None, max_length=1000)
    project_type: Category
    status: Status
    start_date: date
    end_date: date | None = None
    budget: Amount
    currency: CurrencyCode = DEFAULT_CURRENCY

    _check_end = field_validator("end_date")(not_before("start_date"))


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: str
    company_id: int
    client_id: int
    project_name: str
    description: str | None
    project_type: str
    status: str
    start_date: date
    end_date: date | None
    budget: Decimal
    currency: str
