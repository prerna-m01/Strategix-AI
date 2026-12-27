from datetime import date

from pydantic import BaseModel, ConfigDict, field_validator

from backend.app.core.currency import DEFAULT_CURRENCY, CurrencyCode
from backend.app.schemas.fields import Amount, Code, Email, Name, Status, not_before


class ClientCreate(BaseModel):
    client_id: Code
    company_id: int
    client_name: Name
    industry: Name
    contact_person: Name
    email: Email
    location: Name
    contract_start_date: date
    contract_end_date: date | None = None
    annual_contract_value: Amount
    currency: CurrencyCode = DEFAULT_CURRENCY
    status: Status = "active"

    _check_end = field_validator("contract_end_date")(not_before("contract_start_date"))


class ClientResponse(BaseModel):
    id: int
    client_id: str
    company_id: int
    client_name: str
    industry: str
    contact_person: str
    email: str
    location: str
    contract_start_date: date
    contract_end_date: date | None
    annual_contract_value: float
    currency: str
    status: str

    model_config = ConfigDict(
        from_attributes=True,
    )