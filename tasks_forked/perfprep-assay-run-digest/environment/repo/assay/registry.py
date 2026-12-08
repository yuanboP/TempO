"""Evaluators held for the schedules this process has touched."""

from . import compiler
from .schedules import load_schedule

_CACHE = {}


def evaluator_for(schedule_id):
    evaluator = _CACHE.get(schedule_id)
    if evaluator is None:
        evaluator = compiler.build_evaluator(load_schedule(schedule_id))
        _CACHE[schedule_id] = evaluator
    return evaluator


def forget(schedule_id=None):
    if schedule_id is None:
        _CACHE.clear()
    else:
        _CACHE.pop(schedule_id, None)
