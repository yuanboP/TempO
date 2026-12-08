"""One-off questions about a recipe, asked without booking a firing."""

from . import curves


def crossing_minute(recipe, celsius):
    """Minute from ignition at which a firing of `recipe` first hits `celsius`."""
    trace = curves.expand_curve(recipe)
    index = curves.first_at(trace, celsius)
    if index is None:
        return None
    return index + recipe.settle_minutes


def peak_celsius(recipe):
    return curves.peak_of(curves.expand_curve(recipe))


def soak_minutes(recipe, celsius):
    return curves.minutes_above(curves.expand_curve(recipe), celsius)


def run_minutes(recipe):
    return len(curves.expand_curve(recipe)) + recipe.settle_minutes
