"""The demo dataset's figures must agree with each other."""

import csv
from collections import Counter
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "datasets" / "raw"


def _rows(name: str) -> list[dict]:
    with open(RAW / name, encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_yearly_headcount_matches_the_employee_list():
    employees = _rows("employees.csv")
    headcount = [row for row in _rows("business_kpis.csv") if row["metric_name"] == "Headcount"]
    assert headcount

    for row in headcount:
        year = int(row["year"])
        expected = sum(
            1
            for person in employees
            if person["department"] == row["department_name"]
            and int(person["hire_date"][:4]) <= year
        )
        assert float(row["metric_value"]) == expected, (row["department_name"], year)

    latest = max(int(row["year"]) for row in headcount)
    latest_total = sum(float(r["metric_value"]) for r in headcount if int(r["year"]) == latest)
    assert latest_total == len(employees)
    assert Counter(p["department"] for p in employees).keys() == {
        r["department_name"] for r in headcount
    }
