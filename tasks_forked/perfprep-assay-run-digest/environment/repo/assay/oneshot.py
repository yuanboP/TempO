"""Single-reading entry point used by the command line."""

from . import compiler
from .calibration import calibration_context
from .schedules import load_schedule


def evaluate_reading(schedule_id, reading, station):
    """Grade one reading against *schedule_id* for *station*."""
    evaluator = compiler.build_evaluator(load_schedule(schedule_id))
    return evaluator.apply(reading, calibration_context(station))
