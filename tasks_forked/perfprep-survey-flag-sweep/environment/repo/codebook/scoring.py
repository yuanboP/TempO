"""Scales: summing item responses over the records a scale applies to."""

from dataclasses import dataclass, field

from .plan import plan_for


@dataclass(frozen=True)
class Scale:
    """A scale scored over the records matching ``population``."""

    name: str
    items: tuple
    population: str = "true"
    weights: dict = field(default_factory=dict)


def score_record(record, scale):
    """Return the scale total for one record, or None when it does not apply."""
    if not plan_for(scale.population).run(record):
        return None
    total = 0
    for item in scale.items:
        value = record.get(item)
        if isinstance(value, int) and not isinstance(value, bool):
            total += value * scale.weights.get(item, 1)
    return total


def score_wave(records, scale):
    """Return the scale total for each record, None where it does not apply."""
    plan = plan_for(scale.population)
    totals = []
    for record in records:
        if not plan.run(record):
            totals.append(None)
            continue
        total = 0
        for item in scale.items:
            value = record.get(item)
            if isinstance(value, int) and not isinstance(value, bool):
                total += value * scale.weights.get(item, 1)
        totals.append(total)
    return totals


def population_size(records, scale):
    """Return how many records fall inside a scale's population."""
    plan = plan_for(scale.population)
    return sum(1 for record in records if plan.run(record))
