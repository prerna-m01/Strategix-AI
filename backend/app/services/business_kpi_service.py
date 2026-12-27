from sqlalchemy.orm import Session

from backend.app.core.exceptions import (
    DuplicateResourceException,
    InvalidFieldException,
    ResourceNotFoundException,
)
from backend.app.models import BusinessKPI
from backend.app.models.department import Department
from backend.app.repositories.business_kpi_repository import (
    BusinessKPIRepository,
)


class BusinessKPIService:

    def __init__(self, db: Session):
        self.db = db
        self.repository = BusinessKPIRepository(db)

    def get_all_kpis(self):
        return self.repository.get_all()

    def get_department_kpis(self, department_id: int):
        return self.repository.get_by_department(department_id)

    def create_kpi(
        self,
        metric_name: str,
        metric_value: float,
        unit: str,
        year: int,
        department_id: int,
    ):
        self._check(department_id, metric_name, year)

        kpi = BusinessKPI(
            metric_name=metric_name,
            metric_value=metric_value,
            unit=unit,
            year=year,
            department_id=department_id,
        )

        return self.repository.create(kpi)

    def update_kpi(self, kpi_id: int, values: dict):
        """Replaces every field of an existing KPI value."""
        kpi = self.repository.get_by_id(kpi_id)
        if kpi is None:
            raise ResourceNotFoundException("Business KPI")

        self._check(
            values["department_id"], values["metric_name"], values["year"], kpi_id
        )

        for field, value in values.items():
            setattr(kpi, field, value)

        return self.repository.update(kpi)

    def _check(
        self,
        department_id: int,
        metric_name: str,
        year: int,
        kpi_id: int | None = None,
    ):
        """The department exists, and has one value per measure and year
        (the rule the CSV import follows too)."""
        if self.db.get(Department, department_id) is None:
            raise InvalidFieldException("department_id", "This department does not exist.")

        same = self.repository.find(department_id, metric_name, year)
        if same and same.id != kpi_id:
            raise DuplicateResourceException(
                f"{metric_name} for this department in {year}"
            )
