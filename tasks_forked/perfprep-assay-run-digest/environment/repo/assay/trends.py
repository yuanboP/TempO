"""Simple trend figures over a run."""

from .calibration import calibration_context
from .registry import evaluator_for


def exceedance_rate(schedule_id, station, readings):
    """Fraction of readings in a run that crossed a ceiling."""
    if not readings:
        return 0.0
    evaluator = evaluator_for(schedule_id)
    context = calibration_context(station)
    crossed = 0
    for reading in readings:
        if evaluator.apply(reading, context).exceeded:
            crossed += 1
    return crossed / len(readings)


def worst_by_analyte(schedule_id, station, readings):
    """Highest value seen per analyte, in the unit it was reported in."""
    evaluator = evaluator_for(schedule_id)
    context = calibration_context(station)
    peaks = {}
    for reading in readings:
        evaluator.apply(reading, context)
        current = peaks.get(reading.analyte)
        if current is None or reading.value > current:
            peaks[reading.analyte] = reading.value
    return peaks
