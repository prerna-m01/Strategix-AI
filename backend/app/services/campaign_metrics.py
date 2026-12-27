"""Totals over the campaign rows AnalyticsService returns.

Used wherever the backend states campaign totals (agents, executive
report), with the same rules as the dashboard's lib/campaigns.ts:
amounts in different currencies are never added together, and returns
count finished campaigns only, since others have not earned their full
revenue yet.
"""

from math import floor


def finished(rows: list[dict]) -> list[dict]:
    return [row for row in rows if row["status"] == "completed"]


def by_currency(rows: list[dict]) -> dict[str, list[dict]]:
    """Rows per currency, the currency with the most rows first."""
    groups: dict[str, list[dict]] = {}
    for row in rows:
        groups.setdefault(row["currency"], []).append(row)
    return dict(sorted(groups.items(), key=lambda item: (-len(item[1]), item[0])))


def total(rows: list[dict], field: str) -> float:
    return sum(row[field] for row in rows)


def return_per_spent(rows: list[dict]) -> float | None:
    """Revenue per 1 of budget over finished campaigns, or None without
    any budget. `rows` must share one currency."""
    done = finished(rows)
    budget = total(done, "budget")
    return total(done, "revenue_generated") / budget if budget > 0 else None


def return_by_channel(rows: list[dict]) -> list[tuple[str, float]]:
    """(channel, revenue per 1 spent) for finished campaigns, best first.
    `rows` must share one currency."""
    channels: dict[str, list[dict]] = {}
    for row in finished(rows):
        channels.setdefault(row.get("campaign_type") or "Other", []).append(row)
    returns = [(name, return_per_spent(group)) for name, group in channels.items()]
    return sorted(
        ((name, value) for name, value in returns if value is not None),
        key=lambda item: -item[1],
    )


def totals_by_channel(rows: list[dict]) -> list[dict]:
    """Totals per channel, highest revenue first, without planned
    campaigns: the figures behind the dashboard's channel chart.
    `rows` must share one currency."""
    channels: dict[str, list[dict]] = {}
    for row in rows:
        if row["status"] != "planned":
            channels.setdefault(row["campaign_type"] or "Unspecified", []).append(row)

    totals = []
    for name, group in channels.items():
        budget = total(group, "budget")
        revenue = total(group, "revenue_generated")
        totals.append(
            {
                "campaign_type": name,
                "campaigns": len(group),
                "budget": budget,
                "revenue_generated": revenue,
                # Rounded like lib/campaigns.ts, so report and chart agree.
                "roi_percent": (
                    floor((revenue - budget) / budget * 10000 + 0.5) / 100 if budget > 0 else None
                ),
            }
        )
    return sorted(totals, key=lambda item: -item["revenue_generated"])
