from datetime import date
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.currency import DEFAULT_CURRENCY
from backend.app.core.exceptions import (
    DuplicateResourceException,
    InvalidFieldException,
)
from backend.app.models.client import Client
from backend.app.models.company import Company
from backend.app.models.project import Project
from backend.app.repositories.project_repository import ProjectRepository


class ProjectService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = ProjectRepository(db)

    def get_all_projects(self):
        return self.repository.get_all()

    def get_project(self, project_id: int):
        project = self.repository.get_by_id(project_id)

        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found",
            )

        return project

    def get_projects_by_client(self, client_id: int):
        return self.repository.get_by_client_id(client_id)

    def get_projects_by_company(self, company_id: int):
        return self.repository.get_by_company_id(company_id)

    def create_project(
        self,
        project_id: str,
        company_id: int,
        client_id: int,
        project_name: str,
        description: str | None,
        project_type: str,
        status: str,
        start_date: date,
        end_date: date | None,
        budget: Decimal,
        currency: str = DEFAULT_CURRENCY,
    ):
        existing = self.repository.get_by_project_id(project_id)

        if existing:
            raise DuplicateResourceException("Project code")

        self._check_references(company_id, client_id)

        project = Project(
            project_id=project_id,
            company_id=company_id,
            client_id=client_id,
            project_name=project_name,
            description=description,
            project_type=project_type,
            status=status,
            start_date=start_date,
            end_date=end_date,
            budget=budget,
            currency=currency,
        )

        return self.repository.create(project)

    def delete_project(self, project_id: int):
        project = self.get_project(project_id)

        self.repository.delete(project)

        return {"message": "Project deleted successfully"}

    def update_project(self, project_id: int, values: dict):
        """Replaces every field of an existing project."""
        project = self.get_project(project_id)

        same_code = self.repository.get_by_project_id(values["project_id"])
        if same_code and same_code.id != project_id:
            raise DuplicateResourceException("Project code")

        self._check_references(values["company_id"], values["client_id"])

        for field, value in values.items():
            setattr(project, field, value)

        return self.repository.update(project)

    def _check_references(self, company_id: int, client_id: int):
        if self.db.get(Company, company_id) is None:
            raise InvalidFieldException("company_id", "This company does not exist.")

        client = self.db.get(Client, client_id)
        if client is None:
            raise InvalidFieldException("client_id", "This client does not exist.")
        if client.company_id != company_id:
            raise InvalidFieldException("client_id", "This client belongs to another company.")
