from pathlib import Path

import pandas as pd

from backend.app.etl.readers import read_csv
from backend.app.etl.transformers import (
    clean_column_names,
    remove_empty_rows,
    transform_business_kpi_records,
    transform_campaign_records,
    transform_client_records,
    transform_company_records,
    transform_department_records,
    transform_employee_records,
    transform_project_records,
)
from backend.app.etl.validators import (
    validate_not_empty,
    validate_required_columns,
)


EMPLOYEE_COLUMNS = [
    "employee_id",
    "full_name",
    "email",
    "department",
    "job_title",
    "location",
    "employment_type",
    "hire_date",
    "annual_salary",
]


def process_csv(
    file_path: str | Path,
) -> pd.DataFrame:

    df = read_csv(file_path)

    validate_not_empty(df)

    df = clean_column_names(df)

    df = remove_empty_rows(df)

    return df


def process_employee_csv(
    file_path: str | Path,
) -> list[dict]:

    df = process_csv(file_path)

    validate_required_columns(
        df,
        EMPLOYEE_COLUMNS,
    )

    return transform_employee_records(df)


COMPANY_COLUMNS = [
    "name",
    "industry",
    "headquarters",
    "ceo",
]


def process_company_csv(
    file_path: str | Path,
) -> list[dict]:

    df = process_csv(file_path)

    validate_required_columns(
        df,
        COMPANY_COLUMNS,
    )

    return transform_company_records(df)


DEPARTMENT_COLUMNS = [
    "name",
    "description",
    "company_name",
]


def process_department_csv(
    file_path: str | Path,
) -> list[dict]:

    df = process_csv(file_path)

    validate_required_columns(
        df,
        DEPARTMENT_COLUMNS,
    )

    return transform_department_records(df)


CLIENT_COLUMNS = [
    "client_id",
    "company_name",
    "client_name",
    "industry",
    "contact_person",
    "email",
    "location",
    "contract_start_date",
    "contract_end_date",
    "annual_contract_value",
    "status",
]


def process_client_csv(
    file_path: str | Path,
) -> list[dict]:

    df = process_csv(file_path)

    validate_required_columns(
        df,
        CLIENT_COLUMNS,
    )

    return transform_client_records(df)


PROJECT_COLUMNS = [
    "project_id",
    "company_name",
    "client_id",
    "project_name",
    "description",
    "project_type",
    "status",
    "start_date",
    "end_date",
    "budget",
]


def process_project_csv(
    file_path: str | Path,
) -> list[dict]:

    df = process_csv(file_path)

    validate_required_columns(
        df,
        PROJECT_COLUMNS,
    )

    return transform_project_records(df)


CAMPAIGN_COLUMNS = [
    "campaign_id",
    "project_id",
    "campaign_name",
    "campaign_type",
    "status",
    "start_date",
    "end_date",
    "budget",
    "revenue_generated",
]


def process_campaign_csv(
    file_path: str | Path,
) -> list[dict]:

    df = process_csv(file_path)

    validate_required_columns(
        df,
        CAMPAIGN_COLUMNS,
    )

    return transform_campaign_records(df)


BUSINESS_KPI_COLUMNS = [
    "metric_name",
    "metric_value",
    "unit",
    "year",
    "department_name",
    "company_name",
]


def process_business_kpi_csv(
    file_path: str | Path,
) -> list[dict]:

    df = process_csv(file_path)

    validate_required_columns(
        df,
        BUSINESS_KPI_COLUMNS,
    )

    return transform_business_kpi_records(df)