from pydantic import BaseModel, ConfigDict


class DepartmentBase(BaseModel):
    name: str
    description: str
    company_id: int


class DepartmentCreate(DepartmentBase):
    pass


class DepartmentResponse(DepartmentBase):
    id: int
    # The column is nullable, so rows without one must still be listed.
    description: str | None

    model_config = ConfigDict(from_attributes=True)