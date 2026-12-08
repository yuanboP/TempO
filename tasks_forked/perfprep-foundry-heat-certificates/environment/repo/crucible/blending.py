"""Trim additions needed to walk a heat onto a target grade."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TrimPlan:
    heat_id: str
    target_grade: str
    additions: dict


def mean_composition(spectrometer, sample_ids):
    readings = spectrometer.read_many(sample_ids)
    if not readings:
        return {}
    totals = {}
    for channels in readings.values():
        for element, value in channels.items():
            totals[element] = totals.get(element, 0.0) + value
    return {element: round(total / len(readings), 4) for element, total in totals.items()}


def plan_blend(spec_book, spectrometer, heat, target_grade):
    spec = spec_book.for_grade(target_grade)
    mean = mean_composition(spectrometer, heat.sample_ids())
    additions = {}
    for element in sorted(spec):
        low, high = spec[element]
        value = mean.get(element, 0.0)
        if value < low:
            additions[element] = round(low - value, 4)
        elif value > high:
            additions[element] = 0.0
        else:
            additions[element] = 0.0
    return TrimPlan(heat.heat_id, target_grade, additions)
