from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.base import Base

if TYPE_CHECKING:
    from backend.app.models.client import Client
    from backend.app.models.department import Department
    from backend.app.models.project import Project


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        
    )

    industry: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    headquarters: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    ceo: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    # One Company -> Many Departments
    departments: Mapped[list["Department"]] = relationship(
    "Department",
    back_populates="company",
    cascade="all, delete-orphan",
)

    clients: Mapped[list["Client"]] = relationship(
        "Client",
        back_populates="company",
        cascade="all, delete-orphan",
    )

    projects: Mapped[list["Project"]] = relationship(
        "Project",
        back_populates="company",
        cascade="all, delete-orphan",
    )