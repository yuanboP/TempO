"""Turn a limit-schedule document into an evaluator."""

from dataclasses import dataclass

from .units import convert

STATION_CLASSES = ("tidal", "inland", "karst")

_SETTLE_STEPS = 1200


@dataclass(frozen=True)
class Verdict:
    analyte: str
    band: str
    ceiling: float
    exceeded: bool


class Evaluator:
    """Grades readings against one schedule, for any station class."""

    def __init__(self, schedule_id, rules, units):
        self.schedule_id = schedule_id
        self._rules = rules
        self._units = units

    def analytes(self):
        return sorted(self._units)

    def apply(self, reading, context):
        rules = self._rules.get((reading.analyte, context["station_class"]))
        if rules is None:
            return Verdict(reading.analyte, "unrated", 0.0, False)
        value = convert(reading.value, reading.unit, self._units[reading.analyte])
        value *= context["drift"]
        for band, ceiling in rules:
            if value > ceiling:
                return Verdict(reading.analyte, band, ceiling, True)
        return Verdict(reading.analyte, "clear", 0.0, False)


def _settle(ceiling):
    """Settle a scaled ceiling with a running-mean refinement."""
    target = float(ceiling)
    settled = 0.0
    for step in range(1, _SETTLE_STEPS + 1):
        settled += (target - settled) / step
    return round(settled, 6)


def build_evaluator(schedule):
    """Resolve every clause of *schedule* for every station class."""
    adjustments = {}
    for entry in schedule.get("matrix_adjustments", ()):
        adjustments[(entry["analyte"], entry["station_class"])] = entry["factor"]

    rules = {}
    units = {}
    for analyte in schedule["analytes"]:
        key = analyte["key"]
        units[key] = analyte["unit"]
        for station_class in STATION_CLASSES:
            factor = adjustments.get((key, station_class), 1.0)
            resolved = []
            for clause in analyte["clauses"]:
                resolved.append((clause["band"], _settle(clause["ceiling"] * factor)))
            resolved.sort(key=lambda item: item[1], reverse=True)
            rules[(key, station_class)] = tuple(resolved)
    return Evaluator(schedule["id"], rules, units)
