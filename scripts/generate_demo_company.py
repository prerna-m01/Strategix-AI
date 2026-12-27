"""Builds the Corvane Group demo dataset in datasets/raw/*.csv.

    uv run python scripts/generate_demo_company.py          # preview counts
    uv run python scripts/generate_demo_company.py --write  # rewrite the CSVs

Corvane Group is a fictional marketing and communications agency. Every
person, client, project, campaign and figure here is invented; names were
chosen to be fictional and emails use the reserved example.com domain.

The output is deterministic (fixed seed), so re-running produces identical
files. All money is in US dollars. The numbers follow a deliberate story so
the dashboard has something to show:
- the business grows every year, Data & Analytics fastest;
- Health Communications has a margin dip in 2023 and recovers;
- campaign returns differ by channel (email and search lead, TV and
  out-of-home trail) and some campaigns lose money.
"""

import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "datasets" / "raw"
SEED = 2027
TODAY = date(2025, 11, 30)
CURRENCY = "USD"

COMPANY = {
    "name": "Corvane Group",
    "industry": "Marketing & Communications",
    "headquarters": "London, United Kingdom",
    "ceo": "Elena Marsh",
}

# Client-facing divisions earn revenue; support teams do not.
DIVISIONS = {
    "Creative Studio": "Brand strategy, campaigns and creative production.",
    "Media & Performance": "Media planning and buying, search and paid social.",
    "Data & Analytics": "Customer data, measurement and marketing analytics.",
    "Digital Experience": "Websites, apps and e-commerce builds.",
    "Health Communications": "Marketing for healthcare and life-sciences clients.",
}
SUPPORT = {
    "Finance": "Budgeting, billing and financial reporting.",
    "People & Culture": "Hiring, training and employee experience.",
    "Operations": "Project delivery, resourcing and IT.",
}

JOB_TITLES = {
    "Creative Studio": [("Creative Director", 2), ("Art Director", 4), ("Copywriter", 5),
                        ("Designer", 6), ("Brand Strategist", 3)],
    "Media & Performance": [("Media Director", 2), ("Media Planner", 5), ("Paid Search Specialist", 4),
                            ("Paid Social Specialist", 4), ("Performance Analyst", 4)],
    "Data & Analytics": [("Head of Data", 1), ("Data Scientist", 5), ("Data Engineer", 4),
                         ("Analytics Consultant", 4), ("Measurement Lead", 2)],
    "Digital Experience": [("Engineering Lead", 2), ("Software Engineer", 7), ("UX Designer", 4),
                           ("Product Manager", 3), ("QA Engineer", 2)],
    "Health Communications": [("Account Director", 2), ("Medical Writer", 4), ("Healthcare Strategist", 3),
                              ("Regulatory Specialist", 2)],
    "Finance": [("Finance Director", 1), ("Financial Analyst", 3), ("Accountant", 3)],
    "People & Culture": [("People Director", 1), ("Recruiter", 3), ("People Partner", 2)],
    "Operations": [("Operations Director", 1), ("Project Manager", 5), ("Resource Manager", 2),
                   ("IT Specialist", 2)],
}
# Share of staff per department (sums to 1).
DEPARTMENT_SHARE = {
    "Creative Studio": 0.20, "Media & Performance": 0.18, "Data & Analytics": 0.15,
    "Digital Experience": 0.17, "Health Communications": 0.10, "Finance": 0.06,
    "People & Culture": 0.05, "Operations": 0.09,
}
N_EMPLOYEES = 420
SALARY_BANDS = [  # (word in title, low, high) in USD; first match wins
    ("Director", 150_000, 230_000), ("Head", 150_000, 220_000), ("Lead", 115_000, 165_000),
    ("Manager", 90_000, 135_000), ("Scientist", 95_000, 145_000), ("Engineer", 85_000, 140_000),
    ("Architect", 120_000, 170_000), ("Strategist", 75_000, 120_000), ("Consultant", 80_000, 125_000),
]
DEFAULT_SALARY = (55_000, 95_000)
OFFICES = [("London", 30), ("New York", 22), ("Toronto", 10), ("Berlin", 10),
           ("Singapore", 10), ("Sydney", 8), ("Dubai", 5), ("Mumbai", 5)]

FIRST_NAMES = ["Amelia", "Noah", "Sofia", "Liam", "Chloe", "Mateo", "Aisha", "Lucas", "Mei", "Omar",
               "Elena", "Ravi", "Hannah", "Diego", "Yuki", "Kwame", "Priya", "Jonas", "Leila", "Ethan",
               "Ines", "Tariq", "Zara", "Felix", "Nadia", "Hugo", "Asha", "Marco", "Freya", "Kenji",
               "Grace", "Samir", "Lena", "Owen", "Maya", "Arjun", "Clara", "Tomas", "Ada", "Rafael"]
LAST_NAMES = ["Martin", "Okafor", "Silva", "Novak", "Haddad", "Kowalski", "Tanaka", "Moreau", "Iyer",
              "Fischer", "Rossi", "Mensah", "Larsen", "Costa", "Nguyen", "Bauer", "Khan", "Dubois",
              "Reyes", "Andersen", "Patel", "Schmidt", "Walsh", "Ortiz", "Lindqvist", "Byrne", "Sato",
              "Adeyemi", "Varga", "Holm"]

CLIENTS = [  # (name, industry) - fictional businesses
    ("Harborline Retail", "Retail"), ("Crestview Bank", "Financial Services"),
    ("Novagen Therapeutics", "Healthcare"), ("Velora Motors", "Automotive"),
    ("Brightpath Telecom", "Telecommunications"), ("Summit Outdoor Co.", "Retail"),
    ("Lumen Grid Energy", "Energy"), ("Orchid & Ash Cosmetics", "Consumer Goods"),
    ("Pinnacle Mutual Insurance", "Financial Services"), ("Bluewave Airways", "Travel"),
    ("Cedarfield Foods", "Consumer Goods"), ("Quantix Software", "Technology"),
    ("Meridian Stay Hotels", "Travel"), ("Alto Spring Beverages", "Consumer Goods"),
    ("Northgate Freight", "Logistics"), ("Silverleaf Clinics", "Healthcare"),
    ("Everstone Homes", "Real Estate"), ("Kitebird Toys", "Retail"),
    ("Arcadia Streaming", "Media & Entertainment"), ("Ironbridge Machinery", "Manufacturing"),
    ("Solace Wellness", "Healthcare"), ("Tidewater Apparel", "Retail"),
    ("Fernhill Organics", "Consumer Goods"), ("Marlowe Private Bank", "Financial Services"),
    ("Polaris Cloudworks", "Technology"), ("Redwood Pharmacy Group", "Healthcare"),
    ("Saltmarsh Seafood", "Consumer Goods"), ("Tessera Payments", "Financial Services"),
    ("Upland Coffee Roasters", "Consumer Goods"), ("Vantage Fitness Clubs", "Consumer Services"),
    ("Willowby Furniture", "Retail"), ("Zenith Learning", "Education"),
    ("Aurora Electric Vehicles", "Automotive"), ("Beacon Health Insurance", "Healthcare"),
    ("Copperline Telecom", "Telecommunications"), ("Driftwood Resorts", "Travel"),
    ("Evergreen Grocers", "Retail"), ("Foxglove Fashion", "Retail"),
    ("Granite Peak Bank", "Financial Services"), ("Helix Biotech", "Healthcare"),
]
CONTACT_FIRST = ["Alex", "Jamie", "Morgan", "Taylor", "Casey", "Riley", "Jordan", "Avery", "Quinn",
                 "Rowan", "Sam", "Drew", "Robin", "Charlie"]
CONTACT_LAST = ["Brooks", "Chen", "Diaz", "Evans", "Foster", "Gupta", "Hughes", "Ibrahim", "Jensen",
                "Kim", "Lopez", "Murphy", "Nolan", "Park"]

# Project types, and which division usually runs them.
PROJECT_TYPES = {
    "Brand Strategy": "Creative Studio", "Campaign Creative": "Creative Studio",
    "Media Buying": "Media & Performance", "Performance Marketing": "Media & Performance",
    "Data & Analytics": "Data & Analytics", "Customer Data Platform": "Data & Analytics",
    "Website & App Build": "Digital Experience", "E-commerce Growth": "Digital Experience",
    "Healthcare Communications": "Health Communications",
}
PROJECT_THEMES = ["Brand Refresh", "Market Launch", "Loyalty Program", "Omnichannel Rollout",
                  "Audience Insights", "Seasonal Push", "Customer Retention", "Product Launch",
                  "Awareness Drive", "Platform Migration", "Growth Sprint", "Rebrand"]

# Typical revenue earned per dollar of budget, by channel (synthetic).
CAMPAIGN_RETURN = {"Email": 2.4, "Search": 2.1, "Social Media": 1.7, "Content Marketing": 1.6,
                   "Influencer": 1.4, "Video": 1.4, "Display": 1.2, "TV": 1.1, "Out-of-Home": 1.0}
INDUSTRY_LIFT = {"Retail": 1.15, "Consumer Goods": 1.1, "Technology": 1.1, "Financial Services": 0.95,
                 "Healthcare": 0.9, "Travel": 1.0, "Automotive": 1.0, "Telecommunications": 0.95,
                 "Energy": 0.85, "Logistics": 0.9, "Real Estate": 0.85, "Media & Entertainment": 1.05,
                 "Manufacturing": 0.85, "Education": 0.95, "Consumer Services": 1.05}

KPI_YEARS = [2021, 2022, 2023, 2024, 2025]
REVENUE_2025 = {"Creative Studio": 64_000_000, "Media & Performance": 82_000_000,
                "Data & Analytics": 47_000_000, "Digital Experience": 58_000_000,
                "Health Communications": 31_000_000}
ANNUAL_GROWTH = {"Creative Studio": 0.05, "Media & Performance": 0.07, "Data & Analytics": 0.18,
                 "Digital Experience": 0.09, "Health Communications": 0.06}
MARGIN_BASE = {"Creative Studio": 16.0, "Media & Performance": 12.5, "Data & Analytics": 21.0,
               "Digital Experience": 17.5, "Health Communications": 19.0}


def between(rng: random.Random, start: date, end: date) -> date:
    return start + timedelta(days=rng.randint(0, max((end - start).days, 0)))


def weighted(rng: random.Random, pairs):
    return rng.choices([p[0] for p in pairs], weights=[p[1] for p in pairs])[0]


def companies() -> list[dict]:
    return [COMPANY]


def departments() -> list[dict]:
    return [{"name": name, "description": text, "company_name": COMPANY["name"]}
            for name, text in {**DIVISIONS, **SUPPORT}.items()]


def employees(rng: random.Random) -> list[dict]:
    rows, used_names = [], set()
    plan = []
    for department, share in DEPARTMENT_SHARE.items():
        plan += [department] * round(N_EMPLOYEES * share)
    for i, department in enumerate(plan[:N_EMPLOYEES]):
        while True:
            first, last = rng.choice(FIRST_NAMES), rng.choice(LAST_NAMES)
            if (first, last) not in used_names or len(used_names) > 1100:
                break
        used_names.add((first, last))
        title = weighted(rng, JOB_TITLES[department])
        low, high = next(((lo, hi) for word, lo, hi in SALARY_BANDS if word in title), DEFAULT_SALARY)
        code = f"EMP{i + 1:04d}"
        rows.append({
            "employee_id": code,
            "full_name": f"{first} {last}",
            "email": f"{first}.{last}.{code}@example.com".lower(),
            "department": department,
            "job_title": title,
            "location": weighted(rng, OFFICES),
            "employment_type": rng.choices(["Full-Time", "Part-Time", "Contract"], [86, 6, 8])[0],
            "hire_date": between(rng, date(2014, 1, 1), date(2025, 10, 31)).isoformat(),
            "annual_salary": round(rng.randint(low, high), -3),
            "currency": CURRENCY,
        })
    return rows


def clients(rng: random.Random) -> list[dict]:
    rows = []
    for i, (name, industry) in enumerate(CLIENTS):
        start = between(rng, date(2018, 1, 1), date(2025, 3, 31))
        ended = rng.random() < 0.15
        end = start + timedelta(days=rng.randint(540, 1600)) if ended else None
        if end and end >= TODAY:
            end = None
        contact = f"{rng.choice(CONTACT_FIRST)} {rng.choice(CONTACT_LAST)}"
        rows.append({
            "client_id": f"CLI{i + 1:03d}",
            "company_name": COMPANY["name"],
            "client_name": name,
            "industry": industry,
            "contact_person": contact,
            "email": f"{contact.lower().replace(' ', '.')}.cli{i + 1:03d}@example.com",
            "location": weighted(rng, OFFICES),
            "contract_start_date": start.isoformat(),
            "contract_end_date": end.isoformat() if end else "",
            "annual_contract_value": round(rng.randint(500_000, 9_000_000), -4),
            "currency": CURRENCY,
            "status": "inactive" if end else "active",
        })
    return rows


def projects(rng: random.Random, client_rows: list[dict]) -> list[dict]:
    rows = []
    for client in client_rows:
        client_start = date.fromisoformat(client["contract_start_date"])
        client_end = (date.fromisoformat(client["contract_end_date"])
                      if client["contract_end_date"] else TODAY)
        for _ in range(rng.randint(2, 5)):
            project_type = rng.choice(list(PROJECT_TYPES))
            theme = rng.choice(PROJECT_THEMES)
            start = between(rng, client_start, min(client_end, TODAY - timedelta(days=20)))
            end = start + timedelta(days=rng.randint(120, 480))
            if client["status"] == "inactive" or end < TODAY - timedelta(days=60):
                status = "completed"
            else:
                status = rng.choices(["active", "planned", "on_hold", "completed"], [55, 15, 8, 22])[0]
            if status == "planned":
                start = TODAY + timedelta(days=rng.randint(15, 120))
            short = client["client_name"].split()[0]
            rows.append({
                "project_id": f"PRJ{len(rows) + 1:03d}",
                "company_name": COMPANY["name"],
                "client_id": client["client_id"],
                "project_name": f"{short} {theme}",
                "description": f"{project_type} for {client['client_name']} ({client['industry']}).",
                "project_type": project_type,
                "status": status,
                "start_date": start.isoformat(),
                "end_date": min(end, TODAY).isoformat() if status == "completed" else "",
                "budget": round(rng.randint(250_000, 4_500_000), -4),
                "currency": CURRENCY,
            })
    return rows


def campaigns(rng: random.Random, project_rows: list[dict], client_rows: list[dict]) -> list[dict]:
    industry_of = {c["client_id"]: c["industry"] for c in client_rows}
    rows = []
    for project in project_rows:
        project_start = date.fromisoformat(project["start_date"])
        for _ in range(rng.randint(3, 7)):
            channel = rng.choice(list(CAMPAIGN_RETURN))
            budget = round(rng.randint(25_000, 900_000), -3)
            start = project_start + timedelta(days=rng.randint(0, 150))
            end = start + timedelta(days=rng.randint(30, 150))
            if project["status"] == "planned":
                status = "planned"
            elif project["status"] == "completed" or end < TODAY:
                status = "completed"
            elif project["status"] == "on_hold":
                status = "paused"
            else:
                status = rng.choices(["active", "completed"], [75, 25])[0]

            expected = budget * CAMPAIGN_RETURN[channel] * INDUSTRY_LIFT[industry_of[project["client_id"]]]
            revenue = expected * rng.uniform(0.45, 1.45)  # some campaigns lose money
            if status == "planned":
                revenue = 0
            elif status in ("active", "paused"):
                revenue *= rng.uniform(0.25, 0.75)  # results still coming in

            rows.append({
                "campaign_id": f"CMP{len(rows) + 1:04d}",
                "project_id": project["project_id"],
                "campaign_name": f"{project['project_name']} - {channel}",
                "campaign_type": channel,
                "status": status,
                "start_date": start.isoformat(),
                "end_date": "" if status in ("active", "planned", "paused") else min(end, TODAY).isoformat(),
                "budget": budget,
                "revenue_generated": int(round(revenue, -2)),
                "currency": CURRENCY,
            })
    return rows


def kpis(rng: random.Random, employee_rows: list[dict]) -> list[dict]:
    """Yearly results per department. Headcount is counted from the
    employee list (people hired by the end of each year), so the yearly
    table and the employee totals always agree."""
    rows = []

    def add(metric, value, unit, year, department):
        rows.append({"metric_name": metric, "metric_value": value, "unit": unit, "year": year,
                     "department_name": department, "company_name": COMPANY["name"]})

    for department in [*DIVISIONS, *SUPPORT]:
        for year in KPI_YEARS:
            years_back = 2025 - year
            if department in DIVISIONS:
                growth = (1 + ANNUAL_GROWTH[department]) ** -years_back
                add("Revenue", int(round(REVENUE_2025[department] * growth * rng.uniform(0.98, 1.02), -5)),
                    CURRENCY, year, department)
                margin = MARGIN_BASE[department] + rng.uniform(-1.2, 1.2) + (0.4 * (year - 2021))
                if department == "Health Communications" and year == 2023:
                    margin -= 7.5  # the dip the dashboard should surface
                add("Operating Margin", round(margin, 1), "%", year, department)
                add("Client Retention Rate", round(min(97.0, rng.uniform(84, 92) + 0.6 * (year - 2021)), 1),
                    "%", year, department)
            headcount = sum(1 for person in employee_rows
                            if person["department"] == department and int(person["hire_date"][:4]) <= year)
            add("Headcount", headcount, "count", year, department)
    return rows


def main() -> None:
    write = "--write" in sys.argv
    rng = random.Random(SEED)
    client_rows = clients(rng)
    project_rows = projects(rng, client_rows)
    employee_rows = employees(rng)
    files = {
        "companies.csv": companies(),
        "departments.csv": departments(),
        "employees.csv": employee_rows,
        "clients.csv": client_rows,
        "projects.csv": project_rows,
        "campaigns.csv": campaigns(rng, project_rows, client_rows),
        "business_kpis.csv": kpis(rng, employee_rows),
    }
    for name, rows in files.items():
        print(f"{name:20} {len(rows):5} rows")
        if write:
            with open(RAW / name, "w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
    print("\nWritten." if write else "\nPreview only. Run with --write to rewrite datasets/raw.")


if __name__ == "__main__":
    main()
