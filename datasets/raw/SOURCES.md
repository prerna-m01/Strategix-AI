# Raw Dataset Sources

## companies.csv

Extraction date: 2026-09-07

| Field | Value | Source |
|---|---|---|
| name | Publicis Groupe | Official site, multiple pages |
| industry | Communication, Media, Data & Technology | Official press release boilerplate ("Publicis Groupe ... is a global leader in communication ... four main activities: Communication, Media, Data, and Technology"): https://www.publicisgroupe.com/en/news/press-releases/the-supervisory-board-of-publicis-groupe-renews-the-mandate-of-arthur-sadoun-as-chairman-and-ceo-of-publicis-groupe |
| headquarters | 133 Avenue des Champs-Élysées, 75008 Paris, France | Official legal mentions page: https://www.publicisgroupe.com/en/legal-mentions |
| ceo | Arthur Sadoun | Official governance page (https://www.publicisgroupe.com/en/the-groupe/governance) and press release (link above), corroborated by https://en.wikipedia.org/wiki/Arthur_Sadoun |

No values were fabricated. Only the four columns supported by the existing `Company` model/schema were populated.

## departments.csv

Extraction date: 2026-09-07

Rows 1-5 are Publicis Groupe's actual, documented Solutions Hubs / core asset, per the official "About Publicis Groupe" page (https://www.publicisgroupe.com/en/the-groupe/about-publicis-groupe) and "The Power of One" page (https://www.publicisgroupe.com/en/services/the-power-of-one):

- Publicis Communications
- Publicis Media
- Publicis Sapient
- Publicis Health
- Epsilon

Rows 6-8 (Marketing, Finance, Operations) are **not** official Publicis Groupe organizational units. They exist solely because `datasets/raw/employees.csv` (a separate, pre-existing synthetic case-study dataset) references these department names for its employee records, and the ETL loader resolves employee->department by name. They are labeled as such in their `description` field so they are never confused with the real Solutions Hubs above.

All rows use `company_name = Publicis Groupe`, matching the single canonical company in `companies.csv`.

## employees.csv

Provenance reviewed: 2026-09-07 (file predates this review; original creation date unknown).

**This file is entirely synthetic / fabricated case-study data. It is not, and does not claim to be, real Publicis Groupe personnel data.**

Evidence it is synthetic, not factual:
- All email addresses use `@example.com`, the domain IANA/RFC 2606 reserves specifically for documentation and examples — it is never used for real personnel records.
- Names, locations, job titles, hire dates, and salaries have no traceable public source and are not attributable to any real Publicis Groupe employee.
- The project's own `README.md` states: "All business data used in the project is synthetic and intended for educational and portfolio purposes."

This dataset is preserved unchanged because it is part of the existing case study (established in Phase 1 of the ETL work) and other tests/pipelines already depend on its exact shape. It is documented here, rather than replaced, per instruction to avoid fabricating *new* data while being explicit that none of its contents should be presented or relied upon as factual information about Publicis Groupe or its employees.

The `department` values in this file (`Marketing`, `Finance`, `Operations`) are the case-study-only department names described above, not the real Publicis Groupe Solutions Hubs.

## clients.csv

Created: 2026-09-07

**This file is entirely synthetic / fabricated case-study data. It is not, and does not claim to be, real Publicis Groupe client data.**

There is no legitimate public source for this kind of information: real advertising-agency client relationships (specific contact names, emails, contract values, start/end dates) are confidential business data and are not published by Publicis Groupe or any authoritative source. Rather than fabricate data and present it as sourced, or name real companies as fictitious "clients" (which would misrepresent an actual business relationship), this file was built as an explicitly fictitious case-study dataset, following the same synthetic pattern already established for `employees.csv`:

- Company names ("Acme Retail Inc.", "Nova Financial Group") are generic placeholder names, not real companies.
- Contact emails use `@example.com`, the domain IANA/RFC 2606 reserves for documentation and examples.
- Contract dates and values are illustrative figures with no connection to any real contract.

All rows use `company_name = Publicis Groupe` (the canonical company in `companies.csv`), representing Publicis Groupe as the agency serving these fictitious clients.

## projects.csv

Created: 2026-09-07

**This file is entirely synthetic / fabricated case-study data. It is not, and does not claim to be, real Publicis Groupe project data.**

As with `clients.csv`, there is no legitimate public source for real project engagements, budgets, or timelines — this is confidential agency-client business information. This file was built as an explicitly fictitious case-study dataset, one project per existing synthetic client:

- `PRJ001` ("Retail Brand Relaunch") is tied to `CLI001` (Acme Retail Inc.).
- `PRJ002` ("Digital Transformation Rollout") is tied to `CLI002` (Nova Financial Group).
- Project names, descriptions, dates, and budgets are illustrative figures with no connection to any real engagement.

`client_id` references the client's business identifier (e.g. `CLI001`), not a database row number — the ETL loader resolves this to the client's actual primary key via `ClientRepository.get_by_client_id`. All rows use `company_name = Publicis Groupe`, matching the canonical company in `companies.csv`.

## campaigns.csv

Created: 2026-09-08

**This file is entirely synthetic / fabricated case-study data. It is not, and does not claim to be, real Publicis Groupe campaign or performance data.**

As with `clients.csv` and `projects.csv`, real campaign-level marketing performance (spend, revenue attribution) is confidential business information with no legitimate public source. This file was built as an explicitly fictitious case-study dataset, one campaign per existing synthetic project:

- `CMP001` ("Retail Brand Relaunch - Social Launch") is tied to `PRJ001` (Retail Brand Relaunch, for client Acme Retail Inc.). Status `active`, with an illustrative non-zero `revenue_generated` figure, consistent with the project already being underway.
- `CMP002` ("Digital Transformation Rollout - Content Series") is tied to `PRJ002` (Digital Transformation Rollout, for client Nova Financial Group). Status `planned`, with `revenue_generated = 0`, consistent with the project not yet having started generating revenue.

Campaign names, types, dates, budgets, and revenue figures are illustrative figures with no connection to any real engagement, and each campaign's `budget` is a subset of its parent project's `budget`. `project_id` references the project's business identifier (e.g. `PRJ001`), not a database row number — the ETL loader resolves this to the project's actual primary key via `ProjectRepository.get_by_project_id`.

## business_kpis.csv

Created: 2026-09-08

**This file is entirely synthetic / fabricated case-study data. It is not, and does not claim to be, real Publicis Groupe financial or operational performance data.**

Real department-level revenue, retention, and headcount figures are confidential business information with no legitimate public source. This file was built as an explicitly fictitious case-study dataset, using three of the real, documented Solutions Hubs from `departments.csv` (`Publicis Communications`, `Publicis Media`, `Epsilon`) purely as the referenced department, with illustrative metric values that carry no connection to any real reported figure.

`department_name` + `company_name` reference the department's business identifiers, not database row numbers — the ETL loader resolves this pair to the department's actual primary key via the existing `resolve_department_id` (the same function used by the Employees and Departments ETL).

**Dedup/idempotency key:** the `BusinessKPI` model has no unique constraint at the database level (unlike Employees/Companies/Clients/Projects/Campaigns, which all have an explicit unique natural key), and `BusinessKPIService.create_kpi` does no duplicate-checking either. Since this is a business-rule gap, not something inferable from existing code, the user was asked and chose: `load_business_kpis` treats `(department_id, metric_name, year)` as the natural key at the application level — one metric per department per year. This is an application-level dedup check only; no schema change was made.

## Generated expansion (scripts/generate_synthetic_data.py)

Generated: 2026-12-01 | Seed: 2026 (deterministic: re-running produces identical files)

To give the dashboards, trends and revenue model enough data, `scripts/generate_synthetic_data.py` appends **entirely fictitious** rows after the hand-written ones above, which are kept unchanged:

| File | Original rows | Generated rows | Total |
|---|---|---|---|
| employees.csv | 5 (EMP001-005) | 150 (EMP006-155) | 155 |
| clients.csv | 2 (CLI001-002) | 22 (CLI003-024) | 24 |
| projects.csv | 2 (PRJ001-002) | 47 (PRJ003-049) | 49 |
| campaigns.csv | 2 (CMP001-002) | 266 (CMP003-268) | 268 |
| business_kpis.csv | 3 (2024) | 89 (2022-2025) | 92 |

- **People and clients** are invented names; every email uses the reserved `example.com` domain. Client company names are fictional and not meant to refer to real businesses.
- **Campaign revenue** is modelled as budget × a per-campaign-type return × a per-industry factor × random noise (0.6-1.4). Planned campaigns have revenue 0; active and paused campaigns show partial results. This gives the revenue model a learnable but synthetic signal.
- **KPIs** cover 2022-2025: Revenue, Operating Margin, Client Retention Rate and Headcount for the five Solutions Hubs, and Headcount for the three internal departments. 2024 revenue/headcount anchors line up with the hand-written 2024 rows; other years follow a simple growth curve with noise. None of these are real Publicis Groupe figures.
- **Salaries and amounts** for generated rows use a single notional currency. The five original employees keep their existing values, which are on a different scale (see the Currency issue); the schema still records no currency.
- **KPI headcount vs employee rows:** the Headcount KPI is a reported figure per department; `employees.csv` is a small sample of named staff, so the two are not expected to match.

Regenerate with `uv run python scripts/generate_synthetic_data.py --write`, then load with `uv run python -m backend.app.etl.orchestrator` (idempotent: only new rows are added).
