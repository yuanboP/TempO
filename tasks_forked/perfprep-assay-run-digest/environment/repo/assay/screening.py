"""Screening a whole sampling run."""

from .calibration import calibration_context
from .registry import evaluator_for


def screen_run(schedule_id, station, readings):
    """Grade every reading of a run, in order."""
    evaluator = evaluator_for(schedule_id)
    context = calibration_context(station)
    verdicts = []
    for reading in readings:
        verdicts.append(evaluator.apply(reading, context))
    return verdicts


def flagged(schedule_id, station, readings):
    """Return only the readings that crossed a ceiling."""
    evaluator = evaluator_for(schedule_id)
    context = calibration_context(station)
    out = []
    for reading in readings:
        if evaluator.apply(reading, context).exceeded:
            out.append(reading)
    return out
