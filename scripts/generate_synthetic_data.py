"""Expands datasets/raw/*.csv with a larger, clearly synthetic case study.

    uv run python scripts/generate_synthetic_data.py          # preview counts
    uv run python scripts/generate_synthetic_data.py --write  # rewrite CSVs

Deterministic: a fixed random seed means every run produces exactly the
same rows, so re-running never duplicates or reshuffles anything. The
original hand-written rows (EMP001-005, CLI001-002, PRJ001-002,
CMP001-002 and the three 2024 KPIs) are kept unchanged; generated rows
are appended after them. companies.csv and departments.csv are not
touched.

Every generated person, client, project and campaign is fictitious.
Emails use the reserved example.com domain. Campaign revenue is
modelled from budget, campaign type and client industry plus noise, so
the revenue model has a real (synthetic) signal to learn from.
"""

import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "datasets" / "raw"
SEED = 2026
COMPANY = "Publicis Groupe"

N_EMPLOYEES = 150
N_CLIENTS = 22
CAMPAIGNS_PER_PROJECT = (3, 8)
PROJECTS_PER_CLIENT = (1, 3)
KPI_YEARS = [2022, 2023, 2024, 2025]

HUBS = ["Publicis Communications", "Publicis Media", "Publicis Sapient",
        "Publicis Health", "Epsilon"]
INTERNAL = ["Marketing", "Finance", "Operations"]

JOB_TITLES = {
    "Publicis Communications": ["Creative Director", "Copywriter", "Art Director",
                                "Account Manager", "Brand Strategist"],
    "Publicis Media": ["Media Planner", "Media Buyer", "Performance Analyst",
                       "Programmatic Specialist", "Media Director"],
    "Publicis Sapient": ["Software Engineer", "UX Designer", "Product Manager",
                         "Solutions Architect", "Data Engineer"],
    "Publicis Health": ["Medical Writer", "Healthcare Strategist",
                        "Regulatory Specialist", "Account Director"],
    "Epsilon": ["Data Scientist", "CRM Specialist", "Analytics Manager",
                "Marketing Technologist"],
    "Marketing": ["Marketing Manager", "Campaign Strategist", "Content Specialist"],
    "Finance": ["Financial Analyst", "Finance Manager", "Accountant"],
    "Operations": ["Operations Manager", "Project Coordinator", "Resource Planner"],
}
SALARY_RANGE = {  # synthetic annual salary bands, single notional currency
    "Director": (140_000, 220_000), "Manager": (90_000, 150_000),
    "Architect": (120_000, 180_000), "default": (55_000, 110_000),
}
LOCATIONS = ["Paris", "London", "New York", "Chicago", "Toronto", "Berlin",
             "Singapore", "Sydney", "Mumbai", "Bangalore", "Sao Paulo", "Dubai"]
FIRST_NAMES = ["Amelia", "Noah", "Sofia", "Liam", "Chloe", "Mateo", "Aisha", "Lucas",
               "Mei", "Omar", "Elena", "Ravi", "Hannah", "Diego", "Yuki", "Kwame",
               "Priya", "Jonas", "Leila", "Ethan", "Ines", "Tariq", "Zara", "Felix",
               "Nadia", "Hugo", "Asha", "Marco", "Freya", "Kenji"]
LAST_NAMES = ["Martin", "Okafor", "Silva", "Novak", "Haddad", "Kowalski", "Tanaka",
              "Moreau", "Iyer", "Fischer", "Rossi", "Mensah", "Larsen", "Costa",
              "Nguyen", "Bauer", "Khan", "Dubois", "Reyes", "Andersen", "Patel",
              "Schmidt", "Walsh", "Ortiz", "Lindqvist"]

CLIENT_NAMES = ["Harborline Retail", "Crestview Bank", "Novagen Pharmaceuticals",
                "Velora Motors", "Brightpath Telecom", "Summit Outdoor Co.",
                "Lumen Energy", "Orchid Cosmetics", "Pinnacle Insurance",
                "Bluewave Airlines", "Cedarfield Foods", "Quantix Software",
                "Meridian Hotels", "Alto Beverages", "Northgate Logistics",
                "Silverleaf Health", "Everstone Realty", "Kitebird Toys",
                "Arcadia Streaming", "Ironbridge Industrial", "Solace Wellness",
                "Tidewater Apparel"]
INDUSTRIES = {
    "Harborline Retail": "Retail", "Crestview Bank": "Finance",
    "Novagen Pharmaceuticals": "Healthcare", "Velora Motors": "Automotive",
    "Brightpath Telecom": "Telecommunications", "Summit Outdoor Co.": "Retail",
    "Lumen Energy": "Energy", "Orchid Cosmetics": "Consumer Goods",
    "Pinnacle Insurance": "Finance", "Bluewave Airlines": "Travel",
    "Cedarfield Foods": "Consumer Goods", "Quantix Software": "Technology",
    "Meridian Hotels": "Travel", "Alto Beverages": "Consumer Goods",
    "Northgate Logistics": "Logistics", "Silverleaf Health": "Healthcare",
    "Everstone Realty": "Real Estate", "Kitebird Toys": "Retail",
    "Arcadia Streaming": "Media", "Ironbridge Industrial": "Manufacturing",
    "Solace Wellness": "Healthcare", "Tidewater Apparel": "Retail",
}
CONTACT_FIRST = ["Alex", "Jamie", "Morgan", "Taylor", "Casey", "Riley", "Jordan",
                 "Avery", "Quinn", "Rowan", "Sam", "Drew"]
CONTACT_LAST = ["Brooks", "Chen", "Diaz", "Evans", "Foster", "Gupta", "Hughes",
                "Ibrahim", "Jensen", "Kim", "Lopez", "Murphy"]

PROJECT_TYPES = ["Brand Strategy", "Digital Transformation", "Media Buying",
                 "Data & Analytics", "Content Production", "CRM & Loyalty",
                 "E-commerce Growth", "Healthcare Communications"]
PROJECT_THEMES = ["Brand Refresh", "Market Launch", "Loyalty Program",
                  "Omnichannel Rollout", "Audience Insights", "Seasonal Push",
                  "Customer Retention", "Product Launch", "Awareness Drive",
                  "Platform Migration"]

# Typical return on budget by campaign type (synthetic assumptions).
CAMPAIGN_ROI = {"Search": 2.1, "Social Media": 1.7, "Email": 2.6, "Display": 1.3,
                "Video": 1.5, "Content Marketing": 1.6, "Influencer": 1.4,
                "Out-of-Home": 1.1, "TV": 1.2}
INDUSTRY_LIFT = {"Retail": 1.15, "Consumer Goods": 1.1, "Technology": 1.05,
                 "Finance": 0.95, "Healthcare": 0.9, "Travel": 1.0,
                 "Automotive": 1.0, "Telecommunications": 0.95, "Energy": 0.85,
                 "Logistics": 0.9, "Real Estate": 0.85, "Media": 1.05,
                 "Manufacturing": 0.85}

# 2024 anchors so the generated years line up with the hand-written KPIs.
REVENUE_2024 = {"Publicis Communications": 125_000_000, "Publicis Media": 160_000_000,
                "Publicis Sapient": 140_000_000, "Publicis Health": 70_000_000,
                "Epsilon": 110_000_000}
HEADCOUNT_2024 = {"Publicis Communications": 2100, "Publicis Media": 2600,
                  "Publicis Sapient": 3200, "Publicis Health": 900, "Epsilon": 1450,
                  "Marketing": 120, "Finance": 85, "Operations": 140}
YEAR_GROWTH = {2022: 0.88, 2023: 0.94, 2024: 1.0, 2025: 1.05}
# Hand-written KPIs already in business_kpis.csv; never generated over.
ORIGINAL_KPIS = {("Revenue", "Publicis Communications", 2024),
                 ("Client Retention Rate", "Publicis Media", 2024),
                 ("Headcount", "Epsilon", 2024)}


def _date_between(rng: random.Random, start: date, end: date) -> date:
    return start + timedelta(days=rng.randint(0, (end - start).days))


def _salary(rng: random.Random, title: str) -> int:
    band = next((v for k, v in SALARY_RANGE.items() if k in title), SALARY_RANGE["default"])
    return round(rng.randint(*band), -3)


def generate_employees(rng: random.Random) -> list[dict]:
    departments = HUBS * 3 + INTERNAL  # hubs are larger than internal teams
    rows = []
    for i in range(N_EMPLOYEES):
        first, last = rng.choice(FIRST_NAMES), rng.choice(LAST_NAMES)
        department = rng.choice(departments)
        title = rng.choice(JOB_TITLES[department])
        code = f"EMP{i + 6:03d}"
        rows.append({
            "employee_id": code,
            "full_name": f"{first} {last}",
            "email": f"{first}.{last}.{code}@example.com".lower(),
            "department": department,
            "job_title": title,
            "location": rng.choice(LOCATIONS),
            "employment_type": rng.choices(["Full-Time", "Part-Time", "Contract"],
                                           weights=[85, 5, 10])[0],
            "hire_date": _date_between(rng, date(2015, 1, 1), date(2025, 9, 30)).isoformat(),
            "annual_salary": _salary(rng, title),
        })
    return rows


def generate_clients(rng: random.Random) -> list[dict]:
    rows = []
    for i, name in enumerate(CLIENT_NAMES):
        start = _date_between(rng, date(2019, 1, 1), date(2024, 6, 30))
        ended = rng.random() < 0.2
        end = start + timedelta(days=rng.randint(365, 1460)) if ended else None
        if end and end > date(2025, 12, 31):
            end = None
        contact = f"{rng.choice(CONTACT_FIRST)} {rng.choice(CONTACT_LAST)}"
        rows.append({
            "client_id": f"CLI{i + 3:03d}",
            "company_name": COMPANY,
            "client_name": name,
            "industry": INDUSTRIES[name],
            "contact_person": contact,
            "email": f"{contact.lower().replace(' ', '.')}@example.com",
            "location": rng.choice(LOCATIONS),
            "contract_start_date": start.isoformat(),
            "contract_end_date": end.isoformat() if end else "",
            "annual_contract_value": round(rng.randint(400_000, 6_000_000), -4),
            "status": "inactive" if end else "active",
        })
    return rows


def generate_projects(rng: random.Random, clients: list[dict]) -> list[dict]:
    rows = []
    for client in clients:
        for _ in range(rng.randint(*PROJECTS_PER_CLIENT)):
            project_type = rng.choice(PROJECT_TYPES)
            theme = rng.choice(PROJECT_THEMES)
            start = _date_between(rng, date.fromisoformat(client["contract_start_date"]),
                                  date(2025, 9, 30))
            status = rng.choices(["completed", "active", "planned", "on_hold"],
                                 weights=[45, 35, 12, 8])[0]
            end = start + timedelta(days=rng.randint(120, 540))
            short_name = client["client_name"].split()[0]
            rows.append({
                "project_id": f"PRJ{len(rows) + 3:03d}",
                "company_name": COMPANY,
                "client_id": client["client_id"],
                "project_name": f"{short_name} {theme}",
                "description": f"{project_type} engagement for {client['client_name']} "
                               f"({client['industry']}): {theme.lower()}.",
                "project_type": project_type,
                "status": status,
                "start_date": start.isoformat(),
                "end_date": "" if status in ("active", "planned") else end.isoformat(),
                "budget": round(rng.randint(150_000, 3_000_000), -4),
            })
    return rows


def generate_campaigns(rng: random.Random, projects: list[dict],
                       clients: list[dict]) -> list[dict]:
    industry_of = {c["client_id"]: c["industry"] for c in clients}
    rows = []
    for project in projects:
        project_start = date.fromisoformat(project["start_date"])
        for _ in range(rng.randint(*CAMPAIGNS_PER_PROJECT)):
            campaign_type = rng.choice(list(CAMPAIGN_ROI))
            budget = round(rng.randint(20_000, 800_000), -3)
            if project["status"] == "planned":
                status = "planned"
            elif project["status"] == "completed":
                status = "completed"
            else:
                status = rng.choices(["active", "completed", "paused"], weights=[50, 40, 10])[0]
            start = project_start + timedelta(days=rng.randint(0, 120))
            end = start + timedelta(days=rng.randint(30, 180))

            expected = (budget * CAMPAIGN_ROI[campaign_type]
                        * INDUSTRY_LIFT[industry_of[project["client_id"]]])
            revenue = expected * rng.uniform(0.6, 1.4)
            if status == "planned":
                revenue = 0
            elif status in ("active", "paused"):
                revenue *= rng.uniform(0.3, 0.8)  # results still coming in

            rows.append({
                "campaign_id": f"CMP{len(rows) + 3:03d}",
                "project_id": project["project_id"],
                "campaign_name": f"{project['project_name']} - {campaign_type}",
                "campaign_type": campaign_type,
                "status": status,
                "start_date": start.isoformat(),
                "end_date": "" if status in ("active", "planned") else end.isoformat(),
                "budget": budget,
                "revenue_generated": int(round(revenue, -2)),
            })
    return rows


def generate_kpis(rng: random.Random) -> list[dict]:
    rows = []
    for department in HUBS + INTERNAL:
        for year in KPI_YEARS:
            growth = YEAR_GROWTH[year] * rng.uniform(0.97, 1.03)
            headcount = round(HEADCOUNT_2024[department] * growth)
            rows.append({"metric_name": "Headcount", "metric_value": headcount,
                         "unit": "count", "year": year, "department_name": department,
                         "company_name": COMPANY})
            if department not in HUBS:
                continue
            rows += [
                {"metric_name": "Revenue",
                 "metric_value": int(round(REVENUE_2024[department] * growth, -5)),
                 "unit": "USD", "year": year, "department_name": department,
                 "company_name": COMPANY},
                {"metric_name": "Operating Margin",
                 "metric_value": round(rng.uniform(12, 22), 1),
                 "unit": "%", "year": year, "department_name": department,
                 "company_name": COMPANY},
                {"metric_name": "Client Retention Rate",
                 "metric_value": round(rng.uniform(84, 95), 1),
                 "unit": "%", "year": year, "department_name": department,
                 "company_name": COMPANY},
            ]
    return [r for r in rows
            if (r["metric_name"], r["department_name"], r["year"]) not in ORIGINAL_KPIS]


def _read(name: str) -> tuple[list[str], list[dict]]:
    with open(RAW / name, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader.fieldnames or []), list(reader)


def _merge(name: str, key, generated: list[dict]) -> tuple[list[str], list[dict]]:
    """Original rows first (minus any this generator owns), then generated."""
    fields, existing = _read(name)
    generated_keys = {key(row) for row in generated}
    kept = [row for row in existing if key(row) not in generated_keys]
    kept_keys = {key(row) for row in kept}
    return fields, kept + [row for row in generated if key(row) not in kept_keys]


def main() -> None:
    write = "--write" in sys.argv
    rng = random.Random(SEED)
    employees = generate_employees(rng)
    clients = generate_clients(rng)
    projects = generate_projects(rng, clients)
    campaigns = generate_campaigns(rng, projects, clients)
    kpis = generate_kpis(rng)

    plan = {
        "employees.csv": (lambda r: r["employee_id"], employees),
        "clients.csv": (lambda r: r["client_id"], clients),
        "projects.csv": (lambda r: r["project_id"], projects),
        "campaigns.csv": (lambda r: r["campaign_id"], campaigns),
        "business_kpis.csv": (
            lambda r: (r["metric_name"], r["department_name"], str(r["year"])), kpis),
    }
    for name, (key, generated) in plan.items():
        fields, rows = _merge(name, key, generated)
        print(f"{name:20} {len(rows):4} rows "
              f"({len(rows) - len(generated)} original + {len(generated)} generated)")
        if write:
            with open(RAW / name, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)

    print("\nWritten." if write else "\nPreview only. Run with --write to update the CSVs.")


if __name__ == "__main__":
    main()
