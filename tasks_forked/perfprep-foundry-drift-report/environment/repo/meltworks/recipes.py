"""The grade registry and the recipe objects handed to the graders."""

import copy

from . import compiler


class UnknownGrade(KeyError):
    pass


GRADES = {
    "duplex-2205": [
        {"symbol": "Cr", "min": 21.0, "max": 23.0, "weight": 3.0},
        {"symbol": "Ni", "min": 4.5, "max": 6.5, "weight": 2.0},
        {"symbol": "Mo", "min": 2.5, "max": 3.5, "weight": 3.0},
        {"symbol": "N", "min": 0.14, "max": 0.20, "weight": 2.0},
        {"symbol": "C", "max": 0.030, "weight": 4.0},
        {"symbol": "Mn", "max": 2.0, "weight": 1.0},
        {"family": "tramp", "max": 0.020, "weight": 1.0},
        {
            "symbol": "PREN",
            "formula": [["Cr", 1.0], ["Mo", 3.3], ["N", 16.0]],
            "min": 35.0,
            "weight": 3.0,
        },
    ],
    "austenitic-316l": [
        {"symbol": "Cr", "min": 16.5, "max": 18.5, "weight": 3.0},
        {"symbol": "Ni", "min": 10.0, "max": 14.0, "weight": 3.0},
        {"symbol": "Mo", "min": 2.0, "max": 3.0, "weight": 2.0},
        {"symbol": "C", "max": 0.030, "weight": 4.0},
        {"symbol": "Si", "max": 0.75, "weight": 1.0},
        {"family": "tramp", "max": 0.030, "weight": 1.0},
        {
            "symbol": "PREN",
            "formula": [["Cr", 1.0], ["Mo", 3.3], ["N", 16.0]],
            "min": 24.0,
            "weight": 2.0,
        },
    ],
    "martensitic-410": [
        {"symbol": "Cr", "min": 11.5, "max": 13.5, "weight": 3.0},
        {"symbol": "C", "min": 0.08, "max": 0.15, "weight": 3.0},
        {"symbol": "Ni", "max": 0.75, "weight": 2.0},
        {"symbol": "Mn", "max": 1.0, "weight": 1.0},
        {"family": "residual", "max": 0.50, "weight": 1.0},
    ],
    "ferritic-430": [
        {"symbol": "Cr", "min": 16.0, "max": 18.0, "weight": 3.0},
        {"symbol": "C", "max": 0.12, "weight": 2.0},
        {"symbol": "Ni", "max": 0.50, "weight": 2.0},
        {"family": "stabiliser", "max": 0.60, "weight": 1.0},
    ],
}


class Recipe:
    """One grade's rule set, as handed to a grading run."""

    def __init__(self, name, rules):
        self.name = name
        self.rules = rules
        self._program = None

    def program(self):
        if self._program is None:
            self._program = compiler.compile_recipe(self)
        return self._program

    def tighten(self, symbol, low=None, high=None):
        """Narrow one band, e.g. for a customer with a tighter purchase spec."""
        for rule in self.rules:
            if rule.get("symbol") == symbol:
                if low is not None:
                    rule["min"] = low
                if high is not None:
                    rule["max"] = high
        self._program = None
        return self

    def __repr__(self):
        return "Recipe(%r, %d rules)" % (self.name, len(self.rules))


def load(name):
    """A recipe for the named grade, free for the caller to tighten."""
    try:
        rules = GRADES[name]
    except KeyError:
        raise UnknownGrade(name)
    return Recipe(name, copy.deepcopy(rules))


def grade_names():
    return sorted(GRADES)
