import pandas as pd
from sqlalchemy.orm import Session

from backend.app.core.currency import DEFAULT_CURRENCY
from backend.app.models.campaign import Campaign
from backend.app.models.client import Client
from backend.app.models.company import Company
from backend.app.models.project import Project

RAW_COLUMNS = [
    "campaign_id",
    "campaign_code",
    "campaign_name",
    "campaign_type",
    "status",
    "budget",
    "revenue_generated",
    "project_id",
    "project_name",
    "project_type",
    "company_id",
    "company_name",
    "company_industry",
    "client_industry",
]


def extract_campaign_revenue_dataset(db: Session) -> pd.DataFrame:
    """One row per campaign, joined to its project, company and client.

    This is a read-only query against the same SQLAlchemy models used
    everywhere else in the app (Campaign -> Project -> Company, the
    same relationship already established by the ETL/analytics
    layers) — it does not import or depend on AnalyticsRepository,
    AnalyticsService, or any ETL loader, keeping ML code independent
    of the API/dashboard/ETL/analytics layers per project convention.

    Returns the *raw* joined data (including identifier/leakage-risk
    columns like status and company_name) — column selection and
    leakage exclusion happens explicitly in dataset.py, not here.
    """
    rows = (
        db.query(
            Campaign.id.label("campaign_id"),
            Campaign.campaign_id.label("campaign_code"),
            Campaign.campaign_name.label("campaign_name"),
            Campaign.campaign_type.label("campaign_type"),
            Campaign.status.label("status"),
            Campaign.budget.label("budget"),
            Campaign.revenue_generated.label("revenue_generated"),
            Project.id.label("project_id"),
            Project.project_name.label("project_name"),
            Project.project_type.label("project_type"),
            Company.id.label("company_id"),
            Company.name.label("company_name"),
            Company.industry.label("company_industry"),
            Client.industry.label("client_industry"),
        )
        .select_from(Campaign)
        .join(Project, Campaign.project_id == Project.id)
        .join(Company, Project.company_id == Company.id)
        .join(Client, Project.client_id == Client.id)
        # The model's estimates are in this currency (see schemas/ml.py), so
        # amounts in any other must not be mixed into the training data.
        .filter(Campaign.currency == DEFAULT_CURRENCY)
        .all()
    )

    if not rows:
        return pd.DataFrame(columns=RAW_COLUMNS)

    frame = pd.DataFrame([dict(row._mapping) for row in rows])

    frame["budget"] = frame["budget"].astype(float)
    frame["revenue_generated"] = frame["revenue_generated"].astype(float)

    return frame
