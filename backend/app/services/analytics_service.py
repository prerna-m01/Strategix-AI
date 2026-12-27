from sqlalchemy.orm import Session

from backend.app.repositories.analytics_repository import (
    AnalyticsRepository,
)


class AnalyticsService:
    """First Business Intelligence layer: turns the raw aggregation
    queries in AnalyticsRepository into plain dict results (JSON/table
    friendly) and computes the small amount of derived arithmetic that
    doesn't belong in SQL (ROI, "latest year" reduction)."""

    def __init__(self, db: Session):
        self.repository = AnalyticsRepository(db)

    def headcount_by_department(self):
        return [
            {
                "department_id": row.department_id,
                "department_name": row.department_name,
                "company_id": row.company_id,
                "company_name": row.company_name,
                "employee_count": row.employee_count,
            }
            for row in self.repository.headcount_by_department()
        ]

    def average_salary_by_department(self):
        return [
            {
                "department_id": row.department_id,
                "department_name": row.department_name,
                "employee_count": row.employee_count,
                "average_salary": round(
                    float(row.average_salary), 2
                ),
                "currency": row.currency,
            }
            for row in self.repository.average_salary_by_department()
        ]

    def project_counts_by_status(self):
        return [
            {
                "status": row.status,
                "project_count": row.project_count,
            }
            for row in self.repository.project_counts_by_status()
        ]

    def project_counts_by_company(self):
        return [
            {
                "company_id": row.company_id,
                "company_name": row.company_name,
                "project_count": row.project_count,
            }
            for row in self.repository.project_counts_by_company()
        ]

    def campaign_budget_vs_revenue(self):
        results = []

        for row in self.repository.campaign_budget_vs_revenue():
            budget = float(row.budget)
            revenue = float(row.revenue_generated)

            results.append(
                {
                    "campaign_id": row.campaign_id,
                    "campaign_code": row.campaign_code,
                    "campaign_name": row.campaign_name,
                    "campaign_type": row.campaign_type,
                    "status": row.status,
                    "project_id": row.project_id,
                    "project_name": row.project_name,
                    "budget": budget,
                    "revenue_generated": revenue,
                    "net_return": round(revenue - budget, 2),
                    "currency": row.currency,
                    "roi_percent": (
                        round((revenue - budget) / budget * 100, 2)
                        if budget > 0
                        else None
                    ),
                }
            )

        return results

    def client_project_summary(self):
        return [
            {
                "client_id": row.client_id,
                "client_code": row.client_code,
                "client_name": row.client_name,
                "project_count": row.project_count,
                # Budgets in several currencies have no meaningful sum.
                "total_project_budget": (
                    float(row.total_project_budget)
                    if row.currency_count <= 1
                    else None
                ),
                "currency": (
                    row.project_currency or row.client_currency
                    if row.currency_count <= 1
                    else None
                ),
            }
            for row in self.repository.client_project_summary()
        ]

    def department_kpi_latest(self):
        latest_by_key = {}

        for row in self.repository.department_kpi_history():
            key = (row.department_id, row.metric_name)

            if key not in latest_by_key or row.year > latest_by_key[key].year:
                latest_by_key[key] = row

        return [
            {
                "department_id": row.department_id,
                "department_name": row.department_name,
                "company_id": row.company_id,
                "company_name": row.company_name,
                "metric_name": row.metric_name,
                "year": row.year,
                "metric_value": float(row.metric_value),
                "unit": row.unit,
            }
            for row in latest_by_key.values()
        ]

    def department_kpi_by_year(self):
        history = sorted(
            self.repository.department_kpi_history(),
            key=lambda row: (
                row.metric_name,
                row.department_id,
                row.year,
            ),
        )

        return [
            {
                "department_id": row.department_id,
                "department_name": row.department_name,
                "company_id": row.company_id,
                "company_name": row.company_name,
                "metric_name": row.metric_name,
                "year": row.year,
                "metric_value": float(row.metric_value),
                "unit": row.unit,
            }
            for row in history
        ]

    def kpi_yearly_aggregates(self):
        return [
            {
                "year": row.year,
                "metric_name": row.metric_name,
                "unit": row.unit,
                "data_points": row.data_points,
                "average_value": round(
                    float(row.average_value), 2
                ),
                "min_value": float(row.min_value),
                "max_value": float(row.max_value),
            }
            for row in self.repository.kpi_yearly_aggregates()
        ]
