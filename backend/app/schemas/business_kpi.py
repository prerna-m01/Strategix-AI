from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from backend.app.schemas.fields import Category


class BusinessKPIBase(BaseModel):
    metric_name: str
    metric_value: float
    unit: str
    year: int
    department_id: int


class BusinessKPICreate(BusinessKPIBase):
    metric_name: Category
    metric_value: float = Field(allow_inf_nan=False)
    unit: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
    year: int = Field(ge=1900, le=2100)


class BusinessKPIResponse(BusinessKPIBase):
    id: int

    model_config = ConfigDict(from_attributes=True)