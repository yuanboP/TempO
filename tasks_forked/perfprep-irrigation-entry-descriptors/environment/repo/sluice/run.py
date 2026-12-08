"""A single irrigation run against one gate."""

from .locator import Locator


class IrrigationRun:
    """Entries recorded by an operator while a gate is open."""

    def __init__(self, locator_text, opened_at, operator):
        self.locator_text = locator_text
        self.locator = Locator.from_text(locator_text)
        self.opened_at = opened_at
        self.operator = operator
        self.entries = []

    def record(self, minutes, flow_rate, note=""):
        entry = {
            "sequence": len(self.entries) + 1,
            "minutes": minutes,
            "flow_rate": flow_rate,
            "note": note,
        }
        self.entries.append(entry)
        return entry

    def volume(self):
        return sum(e["minutes"] * e["flow_rate"] for e in self.entries)

    def minutes_open(self):
        return sum(e["minutes"] for e in self.entries)
