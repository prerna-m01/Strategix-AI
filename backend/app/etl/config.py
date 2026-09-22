from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[3]

DATASETS_DIR = BASE_DIR / "datasets"

RAW_DATA_DIR = DATASETS_DIR / "raw"
PROCESSED_DATA_DIR = DATASETS_DIR / "processed"
EXTERNAL_DATA_DIR = DATASETS_DIR / "external"


EMPLOYEE_RAW_FILE = RAW_DATA_DIR / "employees.csv"
COMPANY_RAW_FILE = RAW_DATA_DIR / "companies.csv"
DEPARTMENT_RAW_FILE = RAW_DATA_DIR / "departments.csv"
CLIENT_RAW_FILE = RAW_DATA_DIR / "clients.csv"
PROJECT_RAW_FILE = RAW_DATA_DIR / "projects.csv"
CAMPAIGN_RAW_FILE = RAW_DATA_DIR / "campaigns.csv"
BUSINESS_KPI_RAW_FILE = RAW_DATA_DIR / "business_kpis.csv"