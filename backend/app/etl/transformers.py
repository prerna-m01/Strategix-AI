import pandas as pd

from backend.app.core.currency import DEFAULT_CURRENCY, normalize_currency


def add_currency(
    records: pd.DataFrame,
) -> None:
    """Fills the `currency` column in place. The column is optional, and
    a blank cell means the default; an unknown code stops the import."""
    if "currency" not in records.columns:
        records["currency"] = DEFAULT_CURRENCY
        return

    records["currency"] = [
        DEFAULT_CURRENCY
        if pd.isna(value) or not str(value).strip()
        else normalize_currency(str(value))
        for value in records["currency"]
    ]


def clean_column_names(
    df: pd.DataFrame,
) -> pd.DataFrame:

    result = df.copy()

    result.columns = [
        column.strip().lower().replace(" ", "_")
        for column in result.columns
    ]

    return result


def remove_empty_rows(
    df: pd.DataFrame,
) -> pd.DataFrame:

    return df.dropna(how="all").reset_index(drop=True)

def transform_employee_records(
    df: pd.DataFrame,
) -> list[dict]:
    records = df.copy()

    records["hire_date"] = pd.to_datetime(
        records["hire_date"]
    ).dt.date

    records["annual_salary"] = pd.to_numeric(
        records["annual_salary"]
    )

    add_currency(records)

    return records.to_dict(
        orient="records"
    )

def transform_company_records(
    df: pd.DataFrame,
) -> list[dict]:
    records = df.copy()

    for column in ["name", "industry", "headquarters", "ceo"]:
        records[column] = records[column].str.strip()

    return records.to_dict(
        orient="records"
    )

def transform_department_records(
    df: pd.DataFrame,
) -> list[dict]:
    records = df.copy()

    for column in ["name", "description", "company_name"]:
        records[column] = records[column].str.strip()

    return records.to_dict(
        orient="records"
    )

def transform_project_records(
    df: pd.DataFrame,
) -> list[dict]:
    records = df.copy()

    for column in [
        "project_id",
        "company_name",
        "client_id",
        "project_name",
        "project_type",
        "status",
    ]:
        records[column] = records[column].str.strip()

    records["start_date"] = pd.to_datetime(
        records["start_date"]
    ).dt.date

    records["end_date"] = pd.to_datetime(
        records["end_date"]
    ).dt.date

    records["budget"] = pd.to_numeric(records["budget"])

    add_currency(records)

    result = records.to_dict(orient="records")

    for record in result:
        if pd.isna(record["description"]):
            record["description"] = None
        else:
            record["description"] = str(record["description"]).strip()

        if pd.isna(record["end_date"]):
            record["end_date"] = None

    return result

def transform_campaign_records(
    df: pd.DataFrame,
) -> list[dict]:
    records = df.copy()

    for column in [
        "campaign_id",
        "project_id",
        "campaign_name",
        "campaign_type",
        "status",
    ]:
        records[column] = records[column].str.strip()

    records["start_date"] = pd.to_datetime(
        records["start_date"]
    ).dt.date

    records["end_date"] = pd.to_datetime(
        records["end_date"]
    ).dt.date

    records["budget"] = pd.to_numeric(records["budget"])

    records["revenue_generated"] = pd.to_numeric(
        records["revenue_generated"]
    )

    add_currency(records)

    result = records.to_dict(orient="records")

    for record in result:
        if pd.isna(record["end_date"]):
            record["end_date"] = None

    return result

def transform_business_kpi_records(
    df: pd.DataFrame,
) -> list[dict]:
    records = df.copy()

    for column in [
        "metric_name",
        "unit",
        "department_name",
        "company_name",
    ]:
        records[column] = records[column].str.strip()

    records["metric_value"] = pd.to_numeric(
        records["metric_value"]
    )

    records["year"] = pd.to_numeric(
        records["year"]
    ).astype(int)

    return records.to_dict(
        orient="records"
    )

def transform_client_records(
    df: pd.DataFrame,
) -> list[dict]:
    records = df.copy()

    for column in [
        "client_id",
        "company_name",
        "client_name",
        "industry",
        "contact_person",
        "email",
        "location",
        "status",
    ]:
        records[column] = records[column].str.strip()

    records["contract_start_date"] = pd.to_datetime(
        records["contract_start_date"]
    ).dt.date

    records["contract_end_date"] = pd.to_datetime(
        records["contract_end_date"]
    ).dt.date

    records["contract_end_date"] = records["contract_end_date"].apply(
        lambda value: None if pd.isna(value) else value
    )

    records["annual_contract_value"] = pd.to_numeric(
        records["annual_contract_value"]
    )

    add_currency(records)

    return records.to_dict(
        orient="records"
    )