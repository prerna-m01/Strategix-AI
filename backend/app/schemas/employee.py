from datetime import date

from pydantic import BaseModel, ConfigDict, EmailStr

from backend.app.core.currency import DEFAULT_CURRENCY, CurrencyCode


class EmployeeBase(BaseModel):
    employee_id: str
    full_name: str
    email: EmailStr
    department_id: int
    job_title: str
    location: str
    employment_type: str
    hire_date: date
    annual_salary: float
    currency: CurrencyCode = DEFAULT_CURRENCY


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeResponse(EmployeeBase):
    id: int

    model_config = ConfigDict(from_attributes=True)