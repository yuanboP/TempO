"""A booked firing: one recipe, one chamber load."""

from . import curves


class Firing:
    """A scheduled run of `recipe`.

    The trace is expanded when the firing is booked and every reading taken
    off the firing is read from it.
    """

    def __init__(self, recipe, ref="", shelves=4):
        self.recipe = recipe
        self.ref = ref
        self.shelves = shelves
        self._trace = curves.expand_curve(recipe)

    @property
    def trace(self):
        return self._trace

    def total_minutes(self):
        return len(self._trace) + self.recipe.settle_minutes

    def peak_celsius(self):
        return curves.peak_of(self._trace)

    def temperature_at(self, minute):
        return curves.reading_at(self._trace, minute - self.recipe.settle_minutes)

    def soak_minutes(self, celsius):
        return curves.minutes_above(self._trace, celsius)

    def reaches(self, celsius):
        return curves.first_at(self._trace, celsius) is not None

    def cooling_starts(self):
        peak = curves.peak_of(self._trace)
        if peak is None:
            return None
        index = curves.first_at(self._trace, peak)
        return index + self.recipe.settle_minutes

    def __repr__(self):
        return "Firing(%r, ref=%r)" % (self.recipe.name, self.ref)
