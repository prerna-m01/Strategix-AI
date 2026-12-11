# Plain-language dashboard: design note

## Goal
Someone with no finance background can open the dashboard and understand what each page is for, what each number means, and whether it is good or bad.

## Acceptance criteria
- Every sidebar item has a plain-language name and a one-line hint saying what the page answers.
- Page headers describe the page in everyday words.
- Summary cards say what the number *is* ("Money spent on campaigns"), use short numbers (105.8M), and the overview answers "is it working?" with one sentence-style figure ("earned 1.47 for every 1 spent").
- Every finance term on screen (budget, revenue, net return, ROI, KPI, operating margin, client retention, headcount) is explained in an on-page glossary, closed by default.
- Status values read as words ("On hold"), not database codes (`on_hold`).
- Cards placed side by side line up: equal heights, no large empty areas. Long tables span the full width instead of sitting beside a short chart.
- Department KPIs show one row per department with the metrics as columns.

## Frontend
- `lib/routes.ts`: new labels, hints and descriptions; sidebar groups renamed ("Business overview", "Ask & predict", "Behind the scenes").
- `AppShell`: render the hint under each sidebar label.
- `components/ui/Glossary.tsx`: `<details>` panel with term definitions; pages pick which terms to show.
- `SummaryCards`: plain captions, compact numbers, return-per-1-spent card computed from **completed** campaigns only (planned/active would understate it).
- `SectionCard`: `fill` option so a chart card stretches to its row partner's height; charts accept a container height.
- `DepartmentKpiTable`: pivot to department × metric.
- `lib/format.ts`: `formatStatus` for readable statuses.
- Overview layout: campaigns-by-type | headcount, then project status | campaign status, then department results full width.

## Backend
No change. Every new figure is a display-level count or sum over data the API already returns.

## Security
- No new endpoints, inputs or data exposure. All text is rendered through React (escaped). No `dangerouslySetInnerHTML`.
- Glossary and hints are static strings, not data.
