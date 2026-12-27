"""Prioritised next steps from fixed rules, not AI judgement.

Used by the executive report and by the domain agents, so both give the
same advice for the same records.
"""

from dataclasses import dataclass

from backend.app.services.alert_service import Alert
from backend.app.services.campaign_metrics import by_currency, return_by_channel

PRIORITIES = ("High", "Medium", "Low")
MAX_PER_RULE = 3


@dataclass(frozen=True)
class Recommendation:
    priority: str  # one of PRIORITIES
    action: str
    reason: str

    def __str__(self) -> str:
        return f"{self.priority} priority: {self.action} {self.reason}"


def _priority(alert: Alert) -> str:
    return alert.severity.capitalize()


def channel_recommendations(campaigns: list[dict]) -> list[Recommendation]:
    """Where to move the campaign budget, per currency."""
    result = []
    for currency, rows in by_currency(campaigns).items():
        channels = return_by_channel(rows)
        for name, value in reversed(channels):
            if value < 1:
                result.append(
                    Recommendation(
                        "High",
                        f"Cut or rework spending on {name}.",
                        f"Its finished campaigns earned {value:.2f} {currency} for every 1 {currency} spent.",
                    )
                )
        if len(channels) > 1 and channels[0][1] > 1:
            name, value = channels[0]
            result.append(
                Recommendation(
                    "Medium",
                    f"Give {name} a larger share of the campaign budget.",
                    (
                        f"It has the best return: {value:.2f} {currency} for every 1 {currency} "
                        "spent on finished campaigns."
                    ),
                )
            )
    return result


def alert_recommendations(alerts: list[Alert]) -> list[Recommendation]:
    result = []
    by_rule: dict[str, list[Alert]] = {}
    for alert in alerts:
        by_rule.setdefault(alert.rule, []).append(alert)

    for alert in by_rule.get("contract_ending", [])[:MAX_PER_RULE]:
        result.append(
            Recommendation(_priority(alert), f"Start renewal talks with {alert.title}.", alert.detail)
        )
    for alert in by_rule.get("kpi_falling", [])[:MAX_PER_RULE]:
        result.append(
            Recommendation(_priority(alert), f"Find out why this went down: {alert.title}.", alert.detail)
        )
    if losses := by_rule.get("negative_roi"):
        result.append(
            Recommendation(
                "Medium",
                f"Review the finished campaigns that lost money ({len(losses)}), starting with {losses[0].title}.",
                losses[0].detail,
            )
        )
    if empty := by_rule.get("empty_department"):
        names = ", ".join(alert.title for alert in empty[:MAX_PER_RULE])
        result.append(
            Recommendation(
                "Low",
                f"Record the staff of departments that have none ({len(empty)}).",
                f"Without them, headcount and salary figures are incomplete: {names}.",
            )
        )
    return result


def prioritise(recommendations: list[Recommendation]) -> list[Recommendation]:
    """Highest priority first, each one once, otherwise in the given order."""
    return sorted(dict.fromkeys(recommendations), key=lambda item: PRIORITIES.index(item.priority))
