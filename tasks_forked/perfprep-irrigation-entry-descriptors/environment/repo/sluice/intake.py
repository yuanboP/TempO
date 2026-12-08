"""Reading paper gate cards back into the system."""

from .labels import describe
from .run import IrrigationRun


def summarise_card(card):
    """Fold one gate card's header into descriptor fields."""
    summary = describe(card["locator"])
    summary["operator"] = card.get("operator", "unassigned")
    summary["opened_at"] = card.get("opened_at")
    return summary


def open_run(card):
    run = IrrigationRun(card["locator"], card.get("opened_at"), card.get("operator", "unassigned"))
    for reading in card.get("readings", []):
        run.record(reading["minutes"], reading["flow_rate"], reading.get("note", ""))
    return run
